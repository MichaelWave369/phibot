"""PhiDesign IR validation and script-free SVG rendering."""
from html import escape
import re

from .corpus import ROLES, bounded

IR = "phidesign.ir.v1"
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]{0,31}")
KINDS = {"rect", "ellipse", "path", "text"}
FONT = {"sans": "system-ui, sans-serif", "serif": "Georgia, serif", "mono": "monospace"}
COMMANDS = {"M": 2, "L": 2, "Q": 4, "C": 6, "Z": 0}


def fields(value, expected):
    if type(value) is not dict or set(value) != set(expected.split()):
        raise ValueError(f"expected fields: {expected}")


def number(value, low, high):
    if not bounded(value, low, high):
        raise ValueError("invalid numeric field")


def color(value):
    if type(value) is not str or not COLOR.fullmatch(value):
        raise ValueError("expected RGB hex color")


def identifier(value):
    if type(value) is not str or not IDENTIFIER.fullmatch(value):
        raise ValueError("invalid element or group ID")


def member(value, options):
    return type(value) is str and value in options


def validate(doc):
    fields(doc, "schema canvas constraints elements groups relationships")
    if doc["schema"] != IR:
        raise ValueError("unsupported IR schema")
    canvas, constraints, elements = doc["canvas"], doc["constraints"], doc["elements"]
    fields(canvas, "width height background")
    for dimension in ("width", "height"):
        if type(canvas[dimension]) is not int:
            raise ValueError("expected integer canvas size")
        number(canvas[dimension], 240, 2400)
    color(canvas["background"])
    fields(constraints, "margin gap text_contrast")
    number(constraints["margin"], 0, .2)
    number(constraints["gap"], 0, .1)
    number(constraints["text_contrast"], 4.5, 21)
    if type(elements) is not list or not 1 <= len(elements) <= 48:
        raise ValueError("invalid element count")
    ids = set()
    for el in elements:
        if type(el) is not dict or not member(el.get("kind"), KINDS):
            raise ValueError("unknown element kind")
        kind = el["kind"]
        fields(el, "id kind role box rotation scale layer fill" +
               {"text": " text typography", "path": " path", "rect": " radius",
                "ellipse": ""}[kind])
        identifier(el["id"])
        if el["id"] in ids or not member(el["role"], ROLES):
            raise ValueError("duplicate ID or unknown role")
        if (kind == "text") != (el["role"] != "art"):
            raise ValueError("element kind conflicts with semantic role")
        ids.add(el["id"])
        box = el["box"]
        if type(box) is not list or len(box) != 4:
            raise ValueError("box must be [x,y,width,height]")
        for index, value in enumerate(box):
            number(value, -.5 if index < 2 else .001, 1.5)
        number(el["rotation"], -180, 180)
        number(el["scale"], .1, 2)
        if type(el["layer"]) is not int:
            raise ValueError("layer must be an integer")
        number(el["layer"], 0, 255)
        if kind != "text" and type(el["fill"]) is dict:
            fields(el["fill"], "from to angle")
            color(el["fill"]["from"])
            color(el["fill"]["to"])
            number(el["fill"]["angle"], 0, 360)
        else:
            color(el["fill"])
        if kind == "rect":
            number(el["radius"], 0, .5)
        elif kind == "path":
            path = el["path"]
            if type(path) is not list or not 2 <= len(path) <= 64:
                raise ValueError("invalid vector path length")
            for i, command in enumerate(path):
                if (type(command) is not list or not command or
                    not member(command[0], COMMANDS) or
                    len(command) != 1 + COMMANDS[command[0]] or
                    (i == 0 and command[0] != "M")):
                    raise ValueError("invalid vector command")
                for coordinate in command[1:]:
                    number(coordinate, 0, 1)
        elif kind == "text":
            if (type(el["text"]) is not str or not 1 <= len(el["text"]) <= 160 or
                    any(not c.isprintable() for c in el["text"])):
                raise ValueError("invalid text region")
            spec = el["typography"]
            fields(spec, "family size weight align tracking")
            if (not member(spec["family"], FONT) or
                    not member(spec["align"], {"left", "center", "right"}) or
                    type(spec["weight"]) is not int or spec["weight"] not in {400, 600, 700}):
                raise ValueError("invalid typography")
            number(spec["size"], 4, 300)
            number(spec["tracking"], 0, 12)
    groups, group_ids = doc["groups"], set()
    if type(groups) is not list or len(groups) > 48:
        raise ValueError("invalid groups")
    for group in groups:
        fields(group, "id members")
        identifier(group["id"])
        members = group["members"]
        if (group["id"] in ids | group_ids or type(members) is not list or
                not 1 <= len(members) <= 48 or any(not member(item, ids) for item in members) or
                len(set(members)) != len(members)):
            raise ValueError("invalid group membership")
        group_ids.add(group["id"])
    relations = doc["relationships"]
    if type(relations) is not list or len(relations) > 96:
        raise ValueError("invalid relationships")
    for relation in relations:
        fields(relation, "kind source target tolerance")
        if (not member(relation["kind"], {"align-left", "align-top", "above", "before"}) or
                not member(relation["source"], ids) or not member(relation["target"], ids) or
                relation["source"] == relation["target"]):
            raise ValueError("invalid relationship")
        number(relation["tolerance"], 0, .25)
    return doc


def contrast(first, second):
    def light(value):
        channels = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
        linear = [x / 12.92 if x <= .04045 else ((x+.055) / 1.055)**2.4 for x in channels]
        return sum(x*y for x, y in zip(linear, (.2126, .7152, .0722)))
    low, high = sorted((light(first), light(second)))
    return (high + .05) / (low + .05)


def fmt(value):
    return f"{value:.5f}".rstrip("0").rstrip(".")


def svg(doc):
    validate(doc)
    import math

    w, h, bg = (doc["canvas"][key] for key in ("width", "height", "background"))
    fragments = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                 f'viewBox="0 0 {w} {h}" role="img" aria-label="PhiDesigner composition">',
                 f'<rect width="{w}" height="{h}" fill="{bg}"/>']
    for el in sorted(doc["elements"], key=lambda item: (item["layer"], item["id"])):
        x, y, ew, eh = [val * dim for val, dim in zip(el["box"], (w, h, w, h))]
        kind, fill, name = el["kind"], el["fill"], el["id"]
        if type(fill) is dict:
            theta = math.radians(fill["angle"])
            a, b = math.cos(theta)/2, math.sin(theta)/2
            fragments.append(f'<defs><linearGradient id="gradient-{name}" '
                             f'x1="{fmt(.5-a)}" y1="{fmt(.5-b)}" '
                             f'x2="{fmt(.5+a)}" y2="{fmt(.5+b)}">'
                             f'<stop stop-color="{fill["from"]}"/><stop offset="1" '
                             f'stop-color="{fill["to"]}"/></linearGradient></defs>')
            fill = f"url(#gradient-{name})"
        cx, cy = fmt(x + ew/2), fmt(y + eh/2)
        fragments.append(f'<g id="{name}" fill="{fill}" transform="translate({cx} {cy}) '
                         f'rotate({fmt(el["rotation"])}) scale({fmt(el["scale"])}) '
                         f'translate({fmt(-float(cx))} {fmt(-float(cy))})">')
        if kind == "rect":
            fragments.append(f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(ew)}" '
                             f'height="{fmt(eh)}" rx="{fmt(min(ew,eh)*el["radius"])}"/>')
        elif kind == "ellipse":
            fragments.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{fmt(ew/2)}" ry="{fmt(eh/2)}"/>')
        elif kind == "path":
            path = " ".join(" ".join([cmd[0], *[fmt(v * (ew if i % 2 == 0 else eh) +
                                                      (x if i % 2 == 0 else y))
                                                 for i, v in enumerate(cmd[1:])]])
                            for cmd in el["path"])
            fragments.append(f'<path d="{path}"/>')
        else:
            t = el["typography"]
            offset, anchor = {"left": (0,"start"), "center": (.5,"middle"),
                              "right": (1,"end")}[t["align"]]
            fragments.append(f'<clipPath id="clip-{name}"><rect x="{fmt(x)}" y="{fmt(y)}" '
                             f'width="{fmt(ew)}" height="{fmt(eh)}"/></clipPath>'
                             f'<text x="{fmt(x+offset*ew)}" y="{cy}" dominant-baseline="central" '
                             f'text-anchor="{anchor}" font-family="{FONT[t["family"]]}" '
                             f'font-size="{fmt(t["size"])}" font-weight="{t["weight"]}" '
                             f'letter-spacing="{fmt(t["tracking"])}" clip-path="url(#clip-{name})">'
                             f'{escape(el["text"])}</text>')
        fragments.append("</g>")
    return "\n".join([*fragments, "</svg>", ""])
