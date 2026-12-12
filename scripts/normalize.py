import re
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def normalize(raw):
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
    text = text.strip()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    root = ET.fromstring(text)
    root.attrib.pop("width", None)
    root.attrib.pop("height", None)
    root.set("fill", "none")
    root.set("stroke", "currentColor")
    if not root.get("viewBox"):
        root.set("viewBox", "0 0 24 24")
    for el in root.iter():
        el.attrib.pop("id", None)
    return ET.tostring(root, encoding="unicode").strip() + "\n"
