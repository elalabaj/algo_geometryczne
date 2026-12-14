import json
import math
import random
from pathlib import Path

EPS = 1e-9


def normalize_segment(p1, p2, seg_id=None):
    a = (float(p1[0]), float(p1[1]))
    b = (float(p2[0]), float(p2[1]))
    if a[0] > b[0] or (abs(a[0] - b[0]) <= EPS and a[1] > b[1]):
        a, b = b, a
    return {"id": seg_id, "p1": a, "p2": b}


def is_vertical(p1, p2):
    return abs(float(p1[0]) - float(p2[0])) <= EPS


def has_x_collision(segments, candidate_p1, candidate_p2):
    cand_xs = [round(float(candidate_p1[0]), 9), round(float(candidate_p2[0]), 9)]
    for seg in segments:
        existing_xs = [round(seg["p1"][0], 9), round(seg["p2"][0], 9)]
        for cx in cand_xs:
            for ex in existing_xs:
                if abs(cx - ex) <= EPS:
                    return True
    return False


def generate_random_segments(count, x_min, x_max, y_min, y_max, seed=None):
    rng = random.Random(seed)
    result = []
    attempts = 0
    max_attempts = max(1000, count * 200)
    while len(result) < count and attempts < max_attempts:
        attempts += 1
        x1 = round(rng.uniform(x_min, x_max), 2)
        x2 = round(rng.uniform(x_min, x_max), 2)
        y1 = round(rng.uniform(y_min, y_max), 2)
        y2 = round(rng.uniform(y_min, y_max), 2)
        if abs(x1 - x2) <= EPS:
            continue
        p1 = (x1, y1)
        p2 = (x2, y2)
        if has_x_collision(result, p1, p2):
            continue
        result.append(normalize_segment(p1, p2, len(result)))
    return result


def save_segments(segments, filepath):
    payload = [
        {
            "id": s.get("id", i),
            "p1": [s["p1"][0], s["p1"][1]],
            "p2": [s["p2"][0], s["p2"][1]],
        }
        for i, s in enumerate(segments)
    ]
    Path(filepath).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_segments(filepath):
    raw = json.loads(Path(filepath).read_text(encoding="utf-8"))
    loaded = []
    for i, item in enumerate(raw):
        p1 = (float(item["p1"][0]), float(item["p1"][1]))
        p2 = (float(item["p2"][0]), float(item["p2"][1]))
        if is_vertical(p1, p2):
            continue
        loaded.append(normalize_segment(p1, p2, item.get("id", i)))
    return loaded


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a, b, c):
    return (
        min(a[0], c[0]) - EPS <= b[0] <= max(a[0], c[0]) + EPS
        and min(a[1], c[1]) - EPS <= b[1] <= max(a[1], c[1]) + EPS
    )


def segment_intersection_point(s1, s2):
    a, b = s1["p1"], s1["p2"]
    c, d = s2["p1"], s2["p2"]

    o1 = _orient(a, b, c)
    o2 = _orient(a, b, d)
    o3 = _orient(c, d, a)
    o4 = _orient(c, d, b)

    if ((o1 > EPS and o2 < -EPS) or (o1 < -EPS and o2 > EPS)) and (
        (o3 > EPS and o4 < -EPS) or (o3 < -EPS and o4 > EPS)
    ):
        denom = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0])
        if abs(denom) <= EPS:
            return None
        t = ((a[0] - c[0]) * (c[1] - d[1]) - (a[1] - c[1]) * (c[0] - d[0])) / denom
        px = a[0] + t * (b[0] - a[0])
        py = a[1] + t * (b[1] - a[1])
        return (px, py)

    candidates = []
    if abs(o1) <= EPS and _on_segment(a, c, b):
        candidates.append(c)
    if abs(o2) <= EPS and _on_segment(a, d, b):
        candidates.append(d)
    if abs(o3) <= EPS and _on_segment(c, a, d):
        candidates.append(a)
    if abs(o4) <= EPS and _on_segment(c, b, d):
        candidates.append(b)

    if candidates:
        return min(candidates, key=lambda pt: (pt[0], pt[1]))
    return None


def brute_force_all_intersections(segments):
    indexed = [normalize_segment(s["p1"], s["p2"], s.get("id", i)) for i, s in enumerate(segments)]
    results = []
    n = len(indexed)
    for i in range(n):
        for j in range(i + 1, n):
            pt = segment_intersection_point(indexed[i], indexed[j])
            if pt is not None:
                results.append(
                    {
                        "point": pt,
                        "segments": (indexed[i], indexed[j]),
                        "ids": (indexed[i]["id"], indexed[j]["id"]),
                    }
                )
    return results


def brute_force_any_intersection(segments):
    found = brute_force_all_intersections(segments)
    if found:
        return True, found[0]
    return False, None


def _y_at_x(seg, x):
    x1, y1 = seg["p1"]
    x2, y2 = seg["p2"]
    if abs(x2 - x1) <= EPS:
        return min(y1, y2)
    t = (x - x1) / (x2 - x1)
    t = max(0.0, min(1.0, t))
    return y1 + t * (y2 - y1)


def _sort_active(active, x):
    return sorted(active, key=lambda s: (_y_at_x(s, x), s["p2"][1], s["id"]))


def _pair_key(s1, s2):
    a, b = s1["id"], s2["id"]
    return (a, b) if str(a) <= str(b) else (b, a)


def _point_key(pt):
    return (round(pt[0], 6), round(pt[1], 6))


def sweep_any_intersection(segments):
    steps, found = sweep_all_intersections(segments, stop_on_first=True)
    has_inter = len(found) > 0
    return has_inter, (found[0] if has_inter else None), steps


def sweep_all_intersections(segments, stop_on_first=False):
    indexed = [normalize_segment(s["p1"], s["p2"], s.get("id", i)) for i, s in enumerate(segments)]
    events = []
    for seg in indexed:
        events.append({"x": seg["p1"][0], "y": seg["p1"][1], "kind": "start", "seg": seg})
        events.append({"x": seg["p2"][0], "y": seg["p2"][1], "kind": "end", "seg": seg})

    events.sort(key=lambda e: (e["x"], {"start": 0, "intersection": 1, "end": 2}[e["kind"]], e["y"]))

    active = []
    scheduled_pairs = set()
    reported_pairs = set()
    intersections = []
    steps = []
    idx = 0

    while idx < len(events):
        ev = events[idx]
        idx += 1
        x = ev["x"]
        kind = ev["kind"]
        active = _sort_active(active, x - 1e-7 if kind == "end" else x + 1e-7)

        newly_found = None
        if kind == "start":
            seg = ev["seg"]
            active.append(seg)
            active = _sort_active(active, x + 1e-7)
            pos = next((k for k, s in enumerate(active) if s["id"] == seg["id"]), -1)
            neighbors = []
            if pos - 1 >= 0:
                neighbors.append(active[pos - 1])
            if pos + 1 < len(active):
                neighbors.append(active[pos + 1])

            for nb in neighbors:
                pkey = _pair_key(seg, nb)
                if pkey not in scheduled_pairs:
                    pt = segment_intersection_point(seg, nb)
                    if pt is not None and pt[0] >= x - EPS:
                        scheduled_pairs.add(pkey)
                        events.append({"x": pt[0], "y": pt[1], "kind": "intersection", "seg": seg, "other": nb, "pt": pt})
                        events.sort(key=lambda e: (e["x"], {"start": 0, "intersection": 1, "end": 2}[e["kind"]], e["y"]))

            msg = f"Zdarzenie: początek odcinka S{seg['id']} w x={x:.2f}"

        elif kind == "end":
            seg = ev["seg"]
            pos = next((k for k, s in enumerate(active) if s["id"] == seg["id"]), -1)
            upper = active[pos - 1] if pos - 1 >= 0 else None
            lower = active[pos + 1] if pos + 1 < len(active) else None
            if pos >= 0:
                active.pop(pos)
            active = _sort_active(active, x - 1e-7)

            if upper is not None and lower is not None:
                pkey = _pair_key(upper, lower)
                if pkey not in scheduled_pairs:
                    pt = segment_intersection_point(upper, lower)
                    if pt is not None and pt[0] >= x - EPS:
                        scheduled_pairs.add(pkey)
                        events.append({"x": pt[0], "y": pt[1], "kind": "intersection", "seg": upper, "other": lower, "pt": pt})
                        events.sort(key=lambda e: (e["x"], {"start": 0, "intersection": 1, "end": 2}[e["kind"]], e["y"]))

            msg = f"Zdarzenie: koniec odcinka S{seg['id']} w x={x:.2f}"

        else:
            s1 = ev["seg"]
            s2 = ev["other"]
            pt = ev["pt"]
            active = _sort_active(active, x - 1e-7)
            i1 = next((k for k, s in enumerate(active) if s["id"] == s1["id"]), -1)
            i2 = next((k for k, s in enumerate(active) if s["id"] == s2["id"]), -1)
            if i1 >= 0 and i2 >= 0:
                active[i1], active[i2] = active[i2], active[i1]
            active = _sort_active(active, x + 1e-7)

            pkey = _pair_key(s1, s2)
            if pkey not in reported_pairs:
                reported_pairs.add(pkey)
                rec = {
                    "point": pt,
                    "segments": (s1, s2),
                    "ids": (s1["id"], s2["id"]),
                }
                intersections.append(rec)
                newly_found = rec

            for target in (s1, s2):
                pos = next((k for k, s in enumerate(active) if s["id"] == target["id"]), -1)
                for adj_idx in (pos - 1, pos + 1):
                    if 0 <= adj_idx < len(active):
                        nb = active[adj_idx]
                        if nb["id"] == target["id"]:
                            continue
                        pkey = _pair_key(target, nb)
                        if pkey not in scheduled_pairs:
                            npt = segment_intersection_point(target, nb)
                            if npt is not None and npt[0] >= x - EPS:
                                scheduled_pairs.add(pkey)
                                events.append({"x": npt[0], "y": npt[1], "kind": "intersection", "seg": target, "other": nb, "pt": npt})
                                events.sort(key=lambda e: (e["x"], {"start": 0, "intersection": 1, "end": 2}[e["kind"]], e["y"]))

            msg = f"Zdarzenie: przecięcie S{s1['id']} i S{s2['id']} w ({pt[0]:.2f}, {pt[1]:.2f})"

        steps.append(
            {
                "sweep_x": x,
                "active_ids": [s["id"] for s in active],
                "intersections": [dict(r) for r in intersections],
                "newly_found": newly_found,
                "msg": msg,
            }
        )

        if stop_on_first and newly_found is not None:
            break

    if not steps:
        steps.append(
            {
                "sweep_x": 0.0,
                "active_ids": [],
                "intersections": [],
                "newly_found": None,
                "msg": "Brak zdarzeń.",
            }
        )

    return steps, intersections


def format_intersections_summary(intersections):
    lines = [f"Liczba wykrytych przecięć: {len(intersections)}"]
    for idx, item in enumerate(intersections, start=1):
        px, py = item["point"]
        id1, id2 = item["ids"]
        lines.append(f"{idx}. ({px:.4f}, {py:.4f}) — odcinki S{id1} oraz S{id2}")
    return "\n".join(lines)


def euclidean_dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])