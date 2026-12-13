# Pass 5b: put web/usrender.js (the renderer) into source/acme_efast/ui/efast_panel.html in place of the copy the
# page carries, keeping the page's own head and game API script as they are. The page loads with OpenDataAsURL,
# so it must stay one self-contained file.   python tools/splice_panel.py
import pathlib
root = pathlib.Path(__file__).resolve().parent.parent
page = root / "source" / "acme_efast" / "ui" / "efast_panel.html"
js = (root / "web" / "usrender.js").read_text(encoding="utf-8")
assert "</script" not in js
h = page.read_text(encoding="utf-8")
a = h.index("<script>") + len("<script>")
b = h.index("</script>", a)
out = h[:a] + js + h[b:]
with open(page, "w", encoding="utf-8", newline="") as fh:
    fh.write(out)
print(page, len(out.encode("utf-8")), "bytes")
