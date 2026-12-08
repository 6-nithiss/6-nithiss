"""Split the official Metrics SVG into fixed-size profile panels."""
import re
from pathlib import Path
import xml.etree.ElementTree as ET

source = Path("contribution-landscape.svg").read_text(encoding="utf-8")
start = source.index('class="items-wrapper"')
body = source[start:source.index("<footer>", start)]
sections = []
depth = 0
for m in re.finditer(r"</?section\b[^>]*>", body):
    if not m.group().startswith("</"):
        if depth == 0:
            begin = m.start()
        depth += 1
    else:
        depth -= 1
        if depth == 0:
            sections.append(body[begin:m.end()])

def headings(section):
    return [re.sub(r"<[^>]*>", "", h).strip() for h in re.findall(r"<h[123]\b[^>]*>(.*?)</h[123]>", section, re.S)]

def plain(section):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", re.sub(r"<svg\b.*?</svg>", "", section, flags=re.S))).strip()

left, right = [], []
for section in sections:
    title = " ".join(headings(section)).lower()
    if any(t in title for t in ("contributions calendar", "most used languages", "language", "overall issues", "pull requests", "issues")) and "community stats" not in title:
        right.append(section)
    elif "coding habits" in title or "starred topics" in title:
        # Keep the header only if the corresponding plugin has data.
        if len(plain(section)) > len(" ".join(headings(section))) + 8:
            left.append(section)
    elif headings(section) or len(section) > 250:
        left.append(section)

if not left or not right or not any("Contributions calendar" in x for x in right):
    raise ValueError("Incomplete official metrics; keeping existing profile panels")

prefix = source[:source.index("<foreignObject")]
prefix = re.sub(r'<svg xmlns="http://www.w3.org/2000/svg"[^>]*>', '<svg xmlns="http://www.w3.org/2000/svg" width="490" height="590" viewBox="0 0 490 590">', prefix, count=1)

def write(name, items):
    data = prefix + '<foreignObject x="0" y="0" width="490" height="590"><div xmlns="http://www.w3.org/1999/xhtml" xmlns:xlink="http://www.w3.org/1999/xlink" class="items-wrapper" style="width:480px;column-count:1;overflow:visible;">' + "\n".join(items) + "</div></foreignObject></svg>"
    ET.fromstring(data)
    Path(name).write_text(data,encoding="utf-8")

# Match the reference order: account information on the left, calendar first on right.
def order(section):
    h = " ".join(headings(section)).lower()
    return 0 if "contributions calendar" in h else 1 if "language" in h else 2
right.sort(key=order)
write("metrics-overview.svg",left)
write("metrics-activity.svg",right)
