"""Saved designs and settings, as small JSON files in one folder."""
import json, os, re, tempfile, threading, time, uuid

DEFAULTS = {"queue_label": "auto", "queue_tape": "auto", "density": "Normal", "nudge_label": [0, 0], "nudge_tape": [0, 0], "loaded": {}}
ID = re.compile(r"[a-f0-9]{12}")
MAX_DESIGNS, MAX_SIZE = 2000, 200_000


class StoreError(Exception):
    pass


class Store:
    def __init__(self, folder, mirror=None):
        self.folder, self.mirror = folder, mirror or None
        self.designs = os.path.join(folder, "designs")
        os.makedirs(self.designs, exist_ok=True)
        self.lock = threading.RLock()
        self.mirror_problem = None

    def _write(self, path, obj):
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
            os.chmod(tmp, 0o644); os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp): os.unlink(tmp)
            raise

    @staticmethod
    def _read(path):
        try:
            with open(path, encoding="utf-8") as f: return json.load(f)
        except (OSError, ValueError): return None

    # settings
    def settings(self):
        got = self._read(os.path.join(self.folder, "settings.json"))
        return {**DEFAULTS, **(got if isinstance(got, dict) else {})}

    def change_settings(self, new):
        with self.lock:
            s = self.settings()
            for k, v in new.items():
                if k in ("queue_label", "queue_tape") and isinstance(v, str) and len(v) < 130: s[k] = v
                elif k == "density" and v in ("Light", "Medium", "Normal", "Dark"): s[k] = v
                elif k in ("nudge_label", "nudge_tape") and isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) and abs(x) <= 10 for x in v): s[k] = v
                elif k == "loaded" and isinstance(v, dict): s[k] = {a: b for a, b in v.items() if a in ("label", "tape") and isinstance(b, dict) and len(json.dumps(b)) < 500}
                else: raise StoreError("That setting can't be saved.")
            self._write(os.path.join(self.folder, "settings.json"), s)
            self._copy_out()
            return s

    # designs
    def all(self):
        out = []
        for n in os.listdir(self.designs):
            if ID.fullmatch(n[:-5]) and n.endswith(".json"):
                d = self._read(os.path.join(self.designs, n))
                if isinstance(d, dict) and isinstance(d.get("design"), dict): out.append(d)
        return sorted(out, key=lambda d: -float(d.get("changed") or 0))

    def save(self, name, design, id=None, changed=None):
        name = re.sub(r"\s+", " ", str(name or "")).strip()[:80] or "Untitled label"
        if not isinstance(design, dict) or len(json.dumps(design)) > MAX_SIZE: raise StoreError("That design can't be saved.")
        with self.lock:
            if id is not None and not ID.fullmatch(str(id)): raise StoreError("That design can't be found.")
            if id is None and len(os.listdir(self.designs)) >= MAX_DESIGNS: raise StoreError("There are too many saved labels. Delete some first.")
            d = {"id": id or uuid.uuid4().hex[:12], "name": name, "changed": changed or time.time(), "design": design}
            self._write(os.path.join(self.designs, d["id"] + ".json"), d)
            self._copy_out()
            return d

    def delete(self, id):
        with self.lock:
            p = os.path.join(self.designs, str(id) + ".json")
            if not ID.fullmatch(str(id)) or not os.path.exists(p): raise StoreError("That design can't be found.")
            os.unlink(p); self._copy_out()

    # backup
    def backup(self):
        return {"app": "label-printer", "format": 1, "saved": time.strftime("%Y-%m-%d %H:%M"), "settings": self.settings(), "designs": self.all()}

    def restore(self, b):
        if not isinstance(b, dict) or b.get("app") != "label-printer" or not isinstance(b.get("designs"), list):
            raise StoreError("That file isn't a Label Printer backup.")
        n = 0
        with self.lock:
            have = {d["id"]: d for d in self.all()}
            mirror, self.mirror = self.mirror, None                # one copy out at the end, not one per label
            try:
                for d in b["designs"][:MAX_DESIGNS]:
                    if isinstance(d, dict) and ID.fullmatch(str(d.get("id"))) and isinstance(d.get("design"), dict):
                        old, when = have.get(d["id"]), d.get("changed")
                        when = float(when) if isinstance(when, (int, float)) else 0
                        if old and float(old.get("changed") or 0) >= when: continue
                        self.save(d.get("name"), d["design"], d["id"], when or None); n += 1
            finally:
                self.mirror = mirror
            self._copy_out()
        return n

    def _copy_out(self):
        if not self.mirror: return
        try:
            self._write(os.path.join(self.mirror, "label-printer-backup.json"), self.backup()); self.mirror_problem = None
        except OSError as e:
            self.mirror_problem = "The backup folder can't be written to: " + (e.strerror or "unknown reason")
