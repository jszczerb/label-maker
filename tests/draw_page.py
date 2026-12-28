"""Draws the page snapshots that page.test.js saves, at a chosen screen size.

WeasyPrint lays out HTML and CSS but isn't a browser, so this is a check of the
layout, not proof of how Chrome or Safari shows it. Usage:
  python3 tests/draw_page.py snapshot.html out.png WIDTH HEIGHT [dark]
"""
import io, os, re, sys
import pypdfium2, weasyprint
src, out, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); dark = "dark" in sys.argv[5:]
static = os.path.join(os.path.dirname(__file__), "..", "labelprinter", "static")
css = open(os.path.join(static, "style.css")).read()

def media(css):                                    # keep only the @media blocks that match this screen
    o, i = "", 0
    while (m := re.compile(r"@media ([^{]+)\{").search(css, i)):
        o += css[i:m.start()]; d, j = 1, m.end()
        while d: d += {"{": 1, "}": -1}.get(css[j], 0); j += 1
        q = m[1]; hit = True
        for k, v in re.findall(r"\((min|max)-width:(\d+)px\)", q): hit &= W >= int(v) if k == "min" else W <= int(v)
        if "prefers-color-scheme" in q: hit = dark
        if "hover" in q or "reduced-motion" in q: hit = False
        if hit: o += css[m.end():j-1]
        i = j
    return o + css[i:]
css = media(css).replace("100dvh", f"{H}px").replace("env(safe-area-inset-bottom)", "0px")
css = re.sub(r"clamp\(150px,30dvh,300px\)", f"{min(300, max(150, .3*H))}px", css)
css = re.sub(r"min\((\d+)px,92vw\)", lambda m: f"{min(int(m[1]), .92*W)}px", css).replace("88vh", f"{.88*H}px").replace("position:sticky", "position:relative").replace("touch-action:none", "")
html = open(src).read()
def field(m):
    tag, attrs, rest = m[1], m[2], m[3] or ""
    t = re.search(r'type="(\w+)"', attrs); t = t[1] if t else "text"
    if "hidden" in attrs: return ""
    if tag == "input" and t == "checkbox": return '<span class="xcheck">%s</span>' % ("✓" if "checked" in attrs else "")
    if tag == "input" and t == "range": return '<span class="xrange"><i></i></span>'
    v = re.search(r'value="([^"]*)"', attrs); v = v[1] if v else ""
    ph = re.search(r'placeholder="([^"]*)"', attrs)
    if tag == "textarea": v = rest.replace("\n", "<br>")
    if tag == "select":
        o = re.search(r"<option[^>]*selected[^>]*>([^<]*)", rest) or re.search(r"<option[^>]*>([^<]*)", rest); v = (o[1] if o else "") + ' <span style="float:right">▾</span>'
    if not v and ph: v = f'<span class="hint">{ph[1]}</span>'
    st = re.search(r'style="([^"]*)"', attrs)
    c = "x" + tag + (" grow" if "grow" in attrs else "")
    return f'<span class="xfield {c}" style="{st[1] if st else ""}">{v or "&nbsp;"}</span>'
html = re.sub(r"<(textarea|select)\b([^>]*)>(.*?)</\1>", field, html, flags=re.S)
html = re.sub(r"<(input)\b([^>]*)()>", field, html)
html = re.sub(r'<link rel="stylesheet"[^>]*>|<script.*?</script>|<noscript>.*?</noscript>', "", html, flags=re.S)
is_open = re.search(r"<dialog[^>]*\bopen\b", html)
extra = f"""@page{{size:{W}px {H}px;margin:0}} body{{height:{H}px;overflow:hidden}} button{{appearance:none;font-size:16px;text-align:center}} .media,.pick,.nm{{text-align:left!important}}
.xfield{{display:block;border:1px solid var(--line);border-radius:10px;background:var(--field);padding:9px 11px;min-height:44px;width:100%}} .row .xfield:not(.grow){{width:auto}} .grow{{width:auto!important}} .xtextarea{{font-size:18px}} .copies .xfield{{width:44px;border-radius:0;padding:9px 0;text-align:center}}
.xcheck{{display:inline-block;width:22px;height:22px;border:1px solid var(--soft);border-radius:4px;text-align:center;line-height:20px;background:var(--field)}}
.xrange{{flex:1;height:5px;background:var(--pick);border-radius:9px}} dialog:not([open]){{display:none}} .toast{{display:none}} main{{min-height:0;overflow:hidden}}
.panel,.item,.db,#items,#zones{{display:block!important}} .panel>*+*,#items>*+*,#zones>*+*,.db>*+*{{margin-top:14px!important}} .item>*+*{{margin-top:10px!important}} #zones:empty{{display:none!important}} #zones:empty+*{{margin-top:14px}}
""" + ("dialog[open]{display:block;position:absolute;z-index:99;left:0;right:0;top:0;%s} " % ("margin:%dpx auto" % int(.06*H) if W >= 900 else "") if is_open else "")
# WeasyPrint sizes <button> oddly inside flex boxes, so draw buttons as plain boxes with the same styles.
html = re.sub(r"<button\b", "<div data-b", html).replace("</button>", "</div>")
css, extra = (re.sub(r"(?<![\w.#-])button(?![\w-])", "[data-b]", c) for c in (css, extra + "[data-b]{display:block;width:fit-content;white-space:nowrap} .media,.pick,.state{white-space:normal} .media{display:flex;width:100%!important} .pick{display:flex;width:100%!important} .state{display:flex} .adders [data-b],.bar .go{width:auto} .grab{display:block} "))
html = html.replace("</head>", f"<style>{css}\n{extra}</style></head>")
pdf = weasyprint.HTML(string=html, base_url=static + "/").write_pdf()
pypdfium2.PdfDocument(io.BytesIO(pdf))[0].render(scale=2 * 96 / 72).to_pil().save(out)
