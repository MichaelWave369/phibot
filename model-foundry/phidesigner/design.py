"""Deterministic decoding, geometric critique and bounded refinement."""
from copy import deepcopy
from itertools import combinations
import math

import numpy as np

from .corpus import TEXT, Slot, slots
from .ir import IR, contrast, validate


def rgb(values):
    return "#" + "".join(f"{round(float(np.clip(x, 0, 1))*255):02x}" for x in values)


def high_contrast(background):
    return max(("#141414", "#ffffff", "#000000"), key=lambda ink: contrast(ink, background))


def font(size, width, height, role, text):
    desired = {"title": 64, "metric": 36, "body": 28, "label": 24, "action": 23}[role]
    return round(max(4, min(size, desired * 2, height * .72, width / (len(text) * .64))), 3)


def anchor_box(slot: Slot, row):
    dx, dy, w, h = np.clip(row[:4], .015, .985)
    return [round(float(v), 7) for v in (slot.x + dx * slot.w, slot.y + dy * slot.h,
                                         w * slot.w, h * slot.h)]


def decode(intent, layout, predictions):
    background, ink = rgb(predictions[:, 4:7].mean(axis=0)), rgb(predictions[:, 7:10].mean(axis=0))
    elements, groups, relations, previous = [], [], [], {}
    for i, (slot, row) in enumerate(zip(layout, predictions, strict=True)):
        name = f"{slot.role}-{i+1}"
        box = anchor_box(slot, row)
        el = {"id": name, "role": slot.role, "box": box, "rotation": 0, "scale": 1,
              "fill": ink, "layer": i}
        if slot.role == "art":
            accent = rgb(row[10:13])
            el["fill"] = {"from": accent, "to": rgb(.68 * row[10:13] + .20),
                          "angle": (intent["seed"] + 61*i) % 360}
            variant = (intent["seed"] + i) % 3
            if variant == 0:
                el.update(kind="ellipse")
            elif variant == 1:
                el.update(kind="rect", radius=.12)
            else:
                el.update(kind="path", path=[["M", 0, .74], ["Q", .28, 0, .60, .16],
                                             ["L", 1, 0], ["L", .81, .82],
                                             ["Q", .45, 1, 0, .95], ["Z"]])
        else:
            text = TEXT[slot.role]
            em = float(row[13]) * min(intent["width"], intent["height"]) * .095
            fs = font(em, box[2]*intent["width"], box[3]*intent["height"], slot.role, text)
            el.update(kind="text", text=text, typography={
                "family": "serif" if intent["objective"] in {"editorial", "invitation"} and
                          slot.role == "title" else "mono" if slot.role in {"label", "metric"} else "sans",
                "size": fs, "weight": 700 if slot.role in {"title", "metric"} else 400,
                "align": "left", "tracking": 0,
            })
        elements.append(el)
        if not groups or slot.row != layout[i-1].row:
            groups.append({"id": f"row-{slot.row+1}", "members": []})
        group = groups[-1]["members"]
        if group:
            for kind in ("before", "align-top"):
                relations.append({"kind": kind, "source": group[-1], "target": name,
                                  "tolerance": .035})
        group.append(name)
        column = (slot.col, slot.count)
        if column in previous:
            for kind in ("above", "align-left"):
                relations.append({"kind": kind, "source": previous[column], "target": name,
                                  "tolerance": .035})
        previous[column] = name
    return validate({"schema": IR, "canvas": {"width": intent["width"], "height": intent["height"],
                                               "background": background},
                     "constraints": {"margin": intent["margin"], "gap": intent["gap"],
                                     "text_contrast": intent["contrast"]},
                     "elements": elements, "groups": groups, "relationships": relations})


def physical_box(element, canvas):
    x, y, w, h = element["box"]
    angle = math.radians(element["rotation"])
    c, s = abs(math.cos(angle)), abs(math.sin(angle))
    ratio = canvas["width"] / canvas["height"]
    nw = element["scale"] * (c*w + s*h/ratio)
    nh = element["scale"] * (s*w*ratio + c*h)
    return x+(w-nw)/2, y+(h-nh)/2, nw, nh


METRICS = ("valid", "canvas_compliance", "overlap_free", "alignment", "spacing",
           "contrast", "role_fulfillment", "hierarchy", "legibility", "intent_adherence")


def critique(doc, intent=None):
    validate(doc)
    canvas, rules, el = doc["canvas"], doc["constraints"], doc["elements"]
    boxes = {item["id"]: physical_box(item, canvas) for item in el}
    epsilon = 1e-6
    m, g = rules["margin"], rules["gap"]
    outside = [key for key, (x, y, w, h) in boxes.items()
               if min(x, y, 1-x-w, 1-y-h) < m-epsilon]
    collisions, cramped = [], []
    for first, second in combinations(boxes, 2):
        ax, ay, aw, ah = boxes[first]
        bx, by, bw, bh = boxes[second]
        dx = max(ax, bx) - min(ax+aw, bx+bw)
        dy = max(ay, by) - min(ay+ah, by+bh)
        if dx < -epsilon and dy < -epsilon:
            collisions.append([first, second])
        if dx < g-epsilon and dy < g-epsilon:
            cramped.append([first, second])
    checks = {"align-left": [], "align-top": [], "above": [], "before": []}
    for relation in doc["relationships"]:
        ax, ay, aw, ah = boxes[relation["source"]]
        bx, by, _, _ = boxes[relation["target"]]
        errors = {"align-left": abs(ax-bx), "align-top": abs(ay-by),
                  "above": max(0., ay+ah-by), "before": max(0., ax+aw-bx)}
        checks[relation["kind"]].append(errors[relation["kind"]] <= relation["tolerance"]+epsilon)
    texts = [item for item in el if item["kind"] == "text"]
    ratios = [contrast(item["fill"], canvas["background"]) for item in texts]
    low = [item["id"] for item, ratio in zip(texts, ratios) if ratio < rules["text_contrast"]]
    bounded_text = []
    for item in texts:
        t = item["typography"]
        available_width = item["box"][2] * canvas["width"]
        available_height = item["box"][3] * canvas["height"]
        if (t["size"] < 10 or t["size"] > available_height + .01 or
                len(item["text"]) * (t["size"]*.64 + t["tracking"]) > available_width + .1):
            bounded_text.append(item["id"])
    top = [item["typography"]["size"] for item in texts if item["role"] == "title"]
    body = [item["typography"]["size"] for item in texts if item["role"] != "title"]
    hierarchy = not (top and body) or min(top) >= 1.15 * max(body)
    alignment = checks["align-left"] + checks["align-top"]
    ordering = checks["above"] + checks["before"]
    layout = slots(intent) if intent else None
    roles = [item["role"] for item in el]
    role_match = roles == [slot.role for slot in layout] if intent else None
    in_slot = None
    if role_match:
        in_slot = sum(
            min(x - slot.x, y - slot.y, slot.x+slot.w-x-w, slot.y+slot.h-y-h) >= -epsilon
            for (x, y, w, h), slot in zip(boxes.values(), layout)
        ) / len(layout)
    elif intent:
        in_slot = 0.
    restrictions = not intent or (
        (canvas["width"], canvas["height"]) == (intent["width"], intent["height"]) and
        (rules["margin"], rules["gap"], rules["text_contrast"]) ==
        (intent["margin"], intent["gap"], intent["contrast"])
    )
    metrics = {"valid": 1., "canvas_compliance": 1.-len(outside)/len(el),
               "overlap_free": float(not collisions),
               "alignment": (sum(alignment)/len(alignment) if alignment else None),
               "spacing": 1.-len(cramped)/max(1, math.comb(len(el), 2)),
               "contrast": 1.-len(low)/len(texts) if texts else None,
               "role_fulfillment": float(role_match) if intent else None,
               "hierarchy": float(hierarchy) if top and body else None,
               "legibility": 1.-len(bounded_text)/len(texts) if texts else None,
               "intent_adherence": in_slot * float(restrictions) if intent else None}
    return {"metrics": metrics, "checks": {
                "outside_margin": outside, "overlaps": collisions, "too_close": cramped,
                "low_contrast": low, "legibility_flags": bounded_text,
                "ordering_violations": len(ordering)-sum(ordering),
                "min_background_contrast": round(min(ratios), 4) if ratios else None},
            "basis": "AABB geometry, approximate font fit and canvas-background contrast"}


def critic_features(report, doc):
    metrics = report["metrics"]
    density = sum(e["box"][2] * e["box"][3] for e in doc["elements"])
    values = [metrics[key] if metrics[key] is not None else 1. for key in METRICS]
    return [*values, min(density, 2.) / 2, len(doc["elements"]) / 48,
            min(report["checks"]["ordering_violations"], 10) / 10]


def project(doc, intent, amount):
    draft = deepcopy(doc)
    targets = slots(intent)
    w, h, bg = (doc["canvas"][key] for key in ("width", "height", "background"))
    if (any(el["kind"] == "text" for el in doc["elements"]) and
            contrast(high_contrast(bg), bg) < intent["contrast"]):
        ink = high_contrast(bg)
        original = np.asarray([int(bg[i:i+2], 16)/255 for i in (1, 3, 5)])
        endpoint = 0 if ink == "#ffffff" else 1
        for fraction in range(1, 33):
            shade = rgb(original + fraction/32*(endpoint-original))
            if contrast(ink, shade) >= intent["contrast"]:
                bg = shade
                draft["canvas"]["background"] = shade
                break
    for el, slot in zip(draft["elements"], targets):
        x, y, ew, eh = el["box"]
        move = lambda a, b: round(a + amount*(b-a), 7)
        tw, th = min(ew, slot.w*.94), min(eh, slot.h*.94)
        tx = min(max(x, slot.x+.025*slot.w), slot.x+.975*slot.w-tw)
        ty = min(max(y, slot.y+.025*slot.h), slot.y+.975*slot.h-th)
        el["box"] = [move(x, tx), move(y, ty), move(ew, tw), move(eh, th)]
        el["rotation"] = move(el["rotation"], 0)
        el["scale"] = move(el["scale"], 1)
        if el["kind"] == "text":
            if contrast(el["fill"], bg) < intent["contrast"]:
                el["fill"] = high_contrast(bg)
            t = el["typography"]
            t["tracking"] = 0
            t["size"] = font(t["size"], el["box"][2]*w, el["box"][3]*h, el["role"], el["text"])
    return draft


def refine(doc, intent, score_model):
    if [e["role"] for e in validate(doc)["elements"]] != [s.role for s in slots(intent)]:
        raise ValueError("refine requires the brief's ordered semantic roles")
    if ((doc["canvas"]["width"], doc["canvas"]["height"]) != (intent["width"], intent["height"]) or
            tuple(doc["constraints"][k] for k in ("margin", "gap", "text_contrast")) !=
            tuple(intent[k] for k in ("margin", "gap", "contrast"))):
        raise ValueError("refine requires matching canvas and constraints")
    current, trace = doc, []
    for _ in range(2):
        candidates = [current, *(project(current, intent, amount) for amount in (.45, .75, 1.))]
        reports = [critique(candidate, intent) for candidate in candidates]
        scores = score_model(np.asarray([critic_features(r, c) for r, c in zip(reports, candidates)]))
        old = reports[0]["metrics"]
        best, best_rank = 0, (0., 0., float(scores[0]))
        for i, report in enumerate(reports[1:], start=1):
            new = report["metrics"]
            changes = {key: new[key] - old[key] for key in old
                       if new[key] is not None and old[key] is not None}
            hard = [changes[k] for k in ("canvas_compliance", "overlap_free",
                                        "spacing", "intent_adherence")]
            if "contrast" in changes:
                hard.append(changes["contrast"])
            if min(hard) < -1e-8 or ("legibility" in changes and changes["legibility"] < -1e-8):
                continue
            rank = (sum(hard), sum(changes.values()), float(scores[i]))
            if rank[:2] > (0., 0.) and rank > best_rank:
                best, best_rank = i, rank
        if best == 0:
            break
        trace.append({"candidate": best, "rule_gain": round(best_rank[1], 6),
                      "critic_before": round(float(scores[0]), 6),
                      "critic_after": round(float(scores[best]), 6)})
        current = candidates[best]
    return current, trace
