"""Finds the printer in CUPS, sends labels to it and says how the job is going."""
import os, re, subprocess, tempfile, threading, time, uuid
from . import layout, raster, simulator

ENV = {"LC_ALL": "C", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}
SIM = "simulator"
_sim_lock, _sim_jobs = threading.Lock(), []


class PrintError(Exception):
    pass


def _run(*cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=15, env=ENV)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", "CUPS isn't installed."
    except subprocess.TimeoutExpired:
        return 124, "", "The print system didn't answer."


def queues():
    """Every CUPS printer: [{name, model, side}], side being label, tape or None."""
    out = []
    for name in _run("lpstat", "-e")[1].split():
        opts = _run("lpoptions", "-p", name)[1]
        m = re.search(r"printer-make-and-model='([^']*)'|printer-make-and-model=(\S+)", opts)
        model = (m[1] or m[2]) if m else ""
        low = model.lower()
        side = None
        if "dymo" in low:
            side = "tape" if "tape" in low else "label" if "labelwriter" in low and "4xl" not in low and "se450" not in low else None
        out.append({"name": name, "model": model, "side": side})
    return out


def choose(kind, settings, found=None):
    """Which printer a label or tape goes to: the one set by hand, else the first Dymo that fits, else none."""
    found = queues() if found is None else found
    want = settings.get("queue_" + kind) or "auto"
    if want == SIM: return SIM
    if want != "auto": return want if any(q["name"] == want for q in found) else None
    return next((q["name"] for q in found if q["side"] == kind), None)


WORDS = [("out-of-paper", "The printer says it's out of labels."), ("media-empty", "The printer says it's out of labels."),
         ("paper-size-undefine", "There's no tape cassette in the printer."), ("paper-size-error", "The tape in the printer is a different width."),
         ("head-overheat", "The print head is too hot. It will carry on when it cools."), ("slot-status", "The label path is blocked."),
         ("busy-error", "The printer is busy."), ("offline", "The printer isn't answering. Is it switched on and plugged in?"),
         ("not available", "The printer isn't answering. Is it switched on and plugged in?"), ("may not be connected", "The printer isn't answering. Is it switched on and plugged in?"),
         ("waiting for printer", "The printer isn't answering. Is it switched on and plugged in?"), ("general-error", "The printer reported an error."),
         ("disabled", "The printer is paused in Ubuntu's printer settings."), ("not accepting", "The printer isn't accepting jobs.")]


def _plain(text):
    low = text.lower()
    return next((say for key, say in WORDS if key in low), None)


def queue_state(name):
    rc, out, _ = _run("lpstat", "-l", "-p", name)
    if rc: return {"ok": False, "text": "The printer isn't set up on this computer yet."}
    trouble = _plain(out)
    return {"ok": not trouble, "text": trouble or "Ready"}


def options(design_media, density):
    o = {"DymoHalftoning": "Default"}
    if design_media.kind == "tape":
        o.update(DymoTapeColor=str(design_media.entry["heat"]), DymoCutOptions="Cut", DymoLabelAlignment="Center", DymoContinuousPaper="0")
    else:
        o.update(DymoPrintQuality="Text", DymoPrintDensity=density if density in ("Light", "Medium", "Normal", "Dark") else "Normal")
    return o


def send(result, copies, queue, settings):
    md = result.media
    nudge = settings.get("nudge_" + md.kind) or [0, 0]
    img = layout.bitmap(result, nudge)
    doc = raster.document(img, md, copies)
    opts = options(md, settings.get("density", "Normal"))
    if queue == SIM:
        return _simulate(doc, img, md, opts, copies, result.rot)
    fd, path = tempfile.mkstemp(suffix=".ras")
    try:
        with os.fdopen(fd, "wb") as f: f.write(doc)
        cmd = ["lp", "-d", queue, "-t", "Label", "-o", "document-format=application/vnd.cups-raster"]
        for k, v in opts.items(): cmd += ["-o", f"{k}={v}"]
        rc, out, err = _run(*cmd, "--", path)
    finally:
        os.unlink(path)
    if rc: raise PrintError(_plain(err) or "The print system refused the label: " + err.strip()[:200])
    m = re.search(r"request id is (\S+)", out)
    return {"job": m[1] if m else "", "queue": queue}


def job_state(job):
    """done, waiting or failed, with words for the person."""
    if job.startswith("sim-"):
        return {"state": "done", "text": "Printed on the practice printer."}
    if not re.fullmatch(r"[\w.+@%-]+-\d+", job): return {"state": "failed", "text": "That print job isn't known."}
    if re.search(rf"^{re.escape(job)}\s", _run("lpstat", "-W", "not-completed", "-o")[1], re.M):
        st = queue_state(job.rsplit("-", 1)[0])
        return {"state": "waiting", "text": "Printing." if st["ok"] else st["text"], "trouble": not st["ok"]}
    done = _run("lpstat", "-l", "-W", "completed", "-o", job.rsplit("-", 1)[0])[1]
    m = re.search(rf"^{re.escape(job)}\s.*(?:\n[ \t]+.*)*", done, re.M)
    if m and re.search(r"abort|cancel|stopped", m[0], re.I):
        return {"state": "failed", "text": _plain(m[0]) or "The label didn't print. Check the printer and try again."}
    return {"state": "done", "text": "Sent to the printer."}


def cancel(job):
    if re.fullmatch(r"[\w.+@%-]+-\d+", job): _run("cancel", job)


def _simulate(doc, img, md, opts, copies, rot):
    note = "Dymo's driver isn't installed here, so this shows the dots the app would hand to it."
    if simulator.driver_installed():
        data = simulator.run_driver(doc, md.kind, " ".join(f"{k}={v}" for k, v in opts.items()))
        pages = simulator.read(md.kind, data)
        note = "Read back from the commands that Dymo's driver would send to the printer."
        pic = pages[0]["image"]
        if md.kind == "label": pic = pic.crop((0, 0, img.width, max(img.height, 1)))
        count = len(pages)
    else:
        pic, count = img, copies
    job = {"job": "sim-" + uuid.uuid4().hex[:8], "queue": SIM, "image": pic, "kind": md.kind, "count": count, "note": note, "time": time.time(), "dpi": md.dpi, "rot": rot}
    with _sim_lock:
        _sim_jobs.append(job); del _sim_jobs[:-10]
    return {"job": job["job"], "queue": SIM, "note": note, "pieces": count}


def simulated(job):
    with _sim_lock:
        return next((j for j in _sim_jobs if j["job"] == job), None)
