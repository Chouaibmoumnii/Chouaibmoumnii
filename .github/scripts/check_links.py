"""Fail if any link or image in the README is broken. Standard library only."""
import os
import re
import sys
import urllib.error
import urllib.request

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
targets = set(re.findall(r'(?:href|src|srcset)="([^"#]+)"', text)) | set(re.findall(r"\]\(([^)#\s]+)\)", text))
bad = []
for t in sorted(targets):
    if t.startswith("mailto:"):
        continue
    if t.startswith("http"):
        req = urllib.request.Request(t, headers={"User-Agent": "Mozilla/5.0 (link check)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:  # network error
            code = str(e)
        # LinkedIn answers 999 to bots; treat it as reachable.
        ok = isinstance(code, int) and (code < 400 or code == 999)
    else:
        ok = os.path.exists(os.path.join(os.path.dirname(path) or ".", t))
        code = "missing" if not ok else 200
    print(f"{'ok ' if ok else 'BAD'} {code} {t}")
    if not ok:
        bad.append(t)
sys.exit(1 if bad else 0)
