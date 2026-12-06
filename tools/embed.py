# Re-embeds the page source so the claude.ai page can republish itself with new lesson notes. Run after every page edit, before publishing.
import json, re, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
base = re.sub(r"(?m)^<script type=\"application/json\" id=\"cp-src\">[^\n]*</script>\n?", "", s)
block = '<script type="application/json" id="cp-src">' + json.dumps(base, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"
open(p, "w", encoding="utf-8").write(base + block)
print("embedded", len(base), "chars")
