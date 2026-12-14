import heapq
import json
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

class SweepState:
    def __init__(self):
        self.items = []

    def _y_at(self, seg, x):
        x1, y1 = seg["p1"]
        x2, y2 = seg["p2"]
        if abs(x2 - x1) <= EPS:
            return y1
        return y1 + ((x - x1) / (x2 - x1)) * (y2 - y1)

    def _slope(self, seg):
        x1, y1 = seg["p1"]
        x2, y2 = seg["p2"]
        return (y2 - y1) / (x2 - x1)

    def index_of(self, seg):
        for i, item in enumerate(self.items):
            if item["id"] == seg["id"]:
                return i
        return -1

    def insert(self, seg, x):
        key_y = self._y_at(seg, x)
        key_slope = self._slope(seg)
        pos = 0
        while pos < len(self.items):
            cur = self.items[pos]
            cur_y = self._y_at(cur, x)
            if cur_y > key_y + EPS:
                pos += 1
            elif abs(cur_y - key_y) <= EPS and self._slope(cur) > key_slope + EPS:
                pos += 1
            else:
                break
        self.items.insert(pos, seg)
        return pos

    def remove(self, seg):
        pos = self.index_of(seg)
        if pos >= 0:
            self.items.pop(pos)
        return pos

    def swap(self, s1, s2):
        i1 = self.index_of(s1)
        i2 = self.index_of(s2)
        if i1 >= 0 and i2 >= 0:
            self.items[i1], self.items[i2] = self.items[i2], self.items[i1]
            return min(i1, i2), max(i1, i2)
        return -1, -1

    def neighbors_at(self, pos):
        above = self.items[pos - 1] if pos - 1 >= 0 else None
        below = self.items[pos + 1] if pos + 1 < len(self.items) else None
        return above, below

    def active_ids(self):
        return [s["id"] for s in self.items]


def _pair_key(s1, s2):
    a, b = s1["id"], s2["id"]
    return (a, b) if a < b else (b, a)


def _push_event(q, seq, x, kind, s1, s2=None, pt=None):
    priority = {"start": 0, "intersection": 1, "end": 2}[kind]
    heapq.heappush(q, (x, priority, seq[0], kind, s1, s2, pt))
    seq[0] += 1


def _check_and_enqueue(s_a, s_b, sweep_x, q, seq, in_queue, checked_ids=None):
    if s_a is None or s_b is None:
        return None
    if checked_ids is not None:
        checked_ids[:] = [s_a["id"], s_b["id"]]
    pt = segment_intersection_point(s_a, s_b)
    if pt is None or pt[0] < sweep_x - EPS:
        return None
    pkey = _pair_key(s_a, s_b)
    if pkey in in_queue:
        return None
    in_queue.add(pkey)
    _push_event(q, seq, pt[0], "intersection", s_a, s_b, pt)
    return pt


def sweep_all_intersections(segments, stop_on_first=False):
    indexed = [normalize_segment(s["p1"], s["p2"], s.get("id", i)) for i, s in enumerate(segments)]
    q = []
    seq = [0]
    for seg in indexed:
        _push_event(q, seq, seg["p1"][0], "start", seg)
        _push_event(q, seq, seg["p2"][0], "end", seg)

    t_state = SweepState()
    in_queue = set()
    intersections = []
    steps = []

    while q:
        x, _, _, kind, s1, s2, pt = heapq.heappop(q)

        if kind == "start":
            pos = t_state.insert(s1, x)
            steps.append(
                {
                    "phase": "start",
                    "sweep_x": x,
                    "active_ids": t_state.active_ids(),
                    "intersections": [dict(r) for r in intersections],
                    "newly_found": None,
                    "msg": f"Zdarzenie: początek odcinka S{s1['id']} (x={x:.2f})",
                    "checked_ids": [s1["id"]],
                }
            )

            above, below = t_state.neighbors_at(pos)
            for sa, sb, relation in ((above, s1, "nad"), (s1, below, "pod")):
                if sa is None or sb is None:
                    continue
                found_pt = _check_and_enqueue(sa, sb, x, q, seq, in_queue)
                found_rec = None
                if found_pt is not None:
                    found_rec = {
                        "point": found_pt,
                        "segments": (sa, sb),
                        "ids": (sa["id"], sb["id"]),
                    }
                steps.append(
                    {
                        "phase": "check",
                        "sweep_x": x,
                        "active_ids": t_state.active_ids(),
                        "intersections": [dict(r) for r in intersections],
                        "newly_found": found_rec,
                        "msg": (
                            f"Znaleziono przecięcie S{sa['id']} i S{sb['id']} "
                            f"w ({found_pt[0]:.2f}, {found_pt[1]:.2f})"
                            if found_pt is not None
                            else f"Sprawdzanie pary S{sa['id']} i S{sb['id']} ({relation} nowego odcinka)"
                        ),
                        "checked_ids": [sa["id"], sb["id"]],
                    }
                )

        elif kind == "end":
            pos = t_state.index_of(s1)
            if pos >= 0:
                above, below = t_state.neighbors_at(pos)
            else:
                above, below = None, None

            steps.append(
                {
                    "phase": "end",
                    "sweep_x": x,
                    "active_ids": t_state.active_ids(),
                    "intersections": [dict(r) for r in intersections],
                    "newly_found": None,
                    "msg": f"Zdarzenie: koniec odcinka S{s1['id']} (x={x:.2f})",
                    "checked_ids": [s1["id"]],
                }
            )

            t_state.remove(s1)
            if above is not None and below is not None:
                found_pt = _check_and_enqueue(above, below, x, q, seq, in_queue)
                found_rec = None
                if found_pt is not None:
                    found_rec = {
                        "point": found_pt,
                        "segments": (above, below),
                        "ids": (above["id"], below["id"]),
                    }
                steps.append(
                    {
                        "phase": "check",
                        "sweep_x": x,
                        "active_ids": t_state.active_ids(),
                        "intersections": [dict(r) for r in intersections],
                        "newly_found": found_rec,
                        "msg": (
                            f"Po usunięciu S{s1['id']}: znaleziono przecięcie S{above['id']} i S{below['id']}"
                            f"w ({found_pt[0]:.2f}, {found_pt[1]:.2f})"
                            if found_pt is not None
                            else f"Po usunięciu S{s1['id']}: sprawdzanie pary S{above['id']} i S{below['id']}"
                        ),
                        "checked_ids": [above["id"], below["id"]],
                    }
                )

        else:
            rec = {
                "point": pt,
                "segments": (s1, s2),
                "ids": (s1["id"], s2["id"]),
            }
            intersections.append(rec)

            steps.append(
                {
                    "phase": "intersection",
                    "sweep_x": x,
                    "active_ids": t_state.active_ids(),
                    "intersections": [dict(r) for r in intersections],
                    "newly_found": rec,
                    "msg": f"Nowe przecięcie: S{s1['id']} i S{s2['id']} w ({pt[0]:.2f}, {pt[1]:.2f})",
                    "checked_ids": [s1["id"], s2["id"]],
                }
            )

            low_idx, high_idx = t_state.swap(s1, s2)
            if low_idx >= 0 and high_idx >= 0:
                upper_seg = t_state.items[low_idx]
                lower_seg = t_state.items[high_idx]
                above_upper, _ = t_state.neighbors_at(low_idx)
                _, below_lower = t_state.neighbors_at(high_idx)

                for sa, sb, relation in (
                    (above_upper, upper_seg, "nad zamienionymi"),
                    (lower_seg, below_lower, "pod zamienionymi"),
                ):
                    if sa is None or sb is None:
                        continue
                    found_pt = _check_and_enqueue(sa, sb, x, q, seq, in_queue)
                    found_rec = None
                    if found_pt is not None:
                        found_rec = {
                            "point": found_pt,
                            "segments": (sa, sb),
                            "ids": (sa["id"], sb["id"]),
                        }
                    steps.append(
                        {
                            "phase": "check",
                            "sweep_x": x,
                            "active_ids": t_state.active_ids(),
                            "intersections": [dict(r) for r in intersections],
                            "newly_found": found_rec,
                            "msg": (
                                f"Znaleziono przecięcie S{sa['id']} i S{sb['id']} "
                                f"w ({found_pt[0]:.2f}, {found_pt[1]:.2f})"
                                if found_pt is not None
                                else f"Po zamianie: sprawdzanie pary S{sa['id']} i S{sb['id']} ({relation})"
                            ),
                            "checked_ids": [sa["id"], sb["id"]],
                        }
                    )

        if stop_on_first and kind == "intersection":
            break

    steps.append(
        {
            "sweep_x": x,
            "intersections": [dict(r) for r in intersections],
            "msg": f"Wszyskie zdarzenia przetworzone. Liczba przecięć: {len(intersections)}",
        }
    )

    if not steps:
        steps.append(
            {
                "sweep_x": 0.0,
                "active_ids": [],
                "intersections": [],
                "newly_found": None,
                "msg": "Brak zdarzeń.",
                "checked_ids": [],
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