from pathlib import Path
import re
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
readme = (root / "README.md").read_text(encoding="utf-8")
for phrase in ("SignCore-AI", "Universal Reverse Engineering Tool", "Signal Lab", "private", "AI tools"):
    if phrase not in readme:
        raise ValueError(f"Missing {phrase}")
assets = ("assets/identity-dark.svg", "assets/identity-light.svg")
for name in assets:
    if name not in readme:
        raise ValueError(f"Unreferenced asset: {name}")
    path = root / name
    if path.stat().st_size > 10000:
        raise ValueError(f"Oversize asset: {name}")
    svg = ET.parse(path).getroot()
    if svg.tag != "{http://www.w3.org/2000/svg}svg" or svg.get("viewBox") != "0 0 720 220":
        raise ValueError(f"Unexpected SVG root or geometry: {name}")
    allowed = {"svg", "title", "desc", "rect", "path", "circle", "g", "text", "tspan"}
    for node in svg.iter():
        if node.tag.split("}")[-1] not in allowed:
            raise ValueError(f"Unexpected SVG element: {node.tag}")
        for key, value in node.attrib.items():
            key = key.split("}")[-1].lower()
            if key.startswith("on") or key in {"href", "style"} or re.search(r"url\s*\(", value, re.I):
                raise ValueError(f"Unexpected SVG attribute: {key}")
if not (root / "docs/index.html").is_file():
    raise ValueError("Missing existing public experiment source")
print("Profile checks passed")
