import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

Point = Tuple[float, float]


def cross(a: Point, b: Point, c: Point) -> float:
    return a[0] * b[1] + a[1] * c[0] + b[0] * c[1] - b[1] * c[0] - c[1] * a[0] - a[1] * b[0]


def _signed_area_2(polygon: List[Point]) -> float:
    return sum(
        polygon[i][0] * polygon[(i + 1) % len(polygon)][1]
        - polygon[(i + 1) % len(polygon)][0] * polygon[i][1]
        for i in range(len(polygon))
    )


def ensure_ccw(polygon: List[Point]) -> List[Point]:
    pts = list(polygon)
    if _signed_area_2(pts) < 0:
        pts.reverse()
    return pts


def _prepare_chains(polygon: List[Point]):
    n = len(polygon)
    if n < 3:
        return None

    pts = list(reversed(polygon)) if _signed_area_2(polygon) > 0 else list(polygon)

    top_i = max(range(n), key=lambda i: (pts[i][1], pts[i][0]))
    bottom_i = min(range(n), key=lambda i: (pts[i][1], -pts[i][0]))

    if top_i == bottom_i:
        return None

    points = []
    left = []
    right = []

    # Od top_i do bottom_i w kolejności CW -> łańcuch prawy (y maleje)
    i = top_i
    while i != bottom_i:
        pt = (pts[i][0], pts[i][1])
        points.append((pt[0], pt[1], "right"))
        right.append(pt)
        i = (i + 1) % n

    # Od bottom_i do top_i w kolejności CW -> łańcuch lewy (y rośnie)
    while i != top_i:
        pt = (pts[i][0], pts[i][1])
        points.append((pt[0], pt[1], "left"))
        left.append(pt)
        i = (i + 1) % n

    for k in range(1, len(left)):
        if left[k][1] < left[k - 1][1]:
            return None

    for k in range(1, len(right)):
        if right[k][1] > right[k - 1][1]:
            return None

    sorted_points = sorted(points, key=lambda p: (-p[1], p[0]))
    return n, sorted_points

def categorize_points(polygon: List[Point]):
    n = len(polygon)
    categorized = []
    for i, (x, y) in enumerate(polygon):
        prev = polygon[(i - 1 + n) % n]
        next = polygon[(i + 1) % n]
        c = cross(prev, (x, y), next)
        if prev[1] < y and next[1] < y:
            if c > 0:
                categorized.append((x, y, "początkowy"))
            else:
                categorized.append((x, y, "dzielący"))
        elif prev[1] > y and next[1] > y:
            if c > 0:
                categorized.append((x, y, "końcowy"))
            else:
                categorized.append((x, y, "łączący"))
        elif prev[1] == y and next[1] == y:
            categorized.append((x, y, "współliniowy"))
        else:
            categorized.append((x, y, "prawidłowy"))
    return categorized


def build_triangulation_steps(polygon: List[Point]) -> Optional[List[Dict[str, Any]]]:
    prepared = _prepare_chains(polygon)
    if prepared is None:
        return None

    n, sorted_points = prepared
    diagonals: List[Tuple[Point, Point]] = []
    steps: List[Dict[str, Any]] = []

    stack = [sorted_points[0], sorted_points[1]]
    steps.append({
        "diagonals": list(diagonals),
        "curr": (sorted_points[1][0], sorted_points[1][1]),
        "stack": [(p[0], p[1]) for p in stack],
        "candidate": None,
        "added": None,
        "done": False,
        "msg": "Start stosu",
    })

    print(f"n = {n}, sorted_points = {sorted_points}")
    for idx, (x, y, side) in enumerate(sorted_points[2:]):
        curr_pt = (x, y)

        print(f"Processing point {curr_pt} (index {idx})")

        if idx == n - 3:  # Last point
            print(f"Last point reached: {curr_pt}")
            steps.append({
                "diagonals": list(diagonals),
                "curr": curr_pt,
                "stack": [(s[0], s[1]) for s in stack],
                "candidate": None,
                "added": None,
                "done": False,
                "msg": "Ostatni wierzchołek",
            })
            for p in stack[1:-1]:
                cand = ((p[0], p[1]), curr_pt)
                diagonals.append(cand)
                steps.append({
                    "diagonals": list(diagonals),
                    "curr": curr_pt,
                    "stack": [(s[0], s[1]) for s in stack],
                    "candidate": None,
                    "added": cand,
                    "done": False,
                    "msg": "Ostatni punkt: dodano przekątną",
                })
            break

        if side != stack[-1][2]:
            for p in stack[1:]:
                cand = ((p[0], p[1]), curr_pt)
                steps.append({
                    "diagonals": list(diagonals),
                    "curr": curr_pt,
                    "stack": [(s[0], s[1]) for s in stack],
                    "candidate": cand,
                    "added": None,
                    "done": False,
                    "msg": "Przeciwny łańcuch: sprawdzanie przekątnej",
                })
                diagonals.append(cand)
                steps.append({
                    "diagonals": list(diagonals),
                    "curr": curr_pt,
                    "stack": [(s[0], s[1]) for s in stack],
                    "candidate": None,
                    "added": cand,
                    "done": False,
                    "msg": "Przeciwny łańcuch: dodano przekątną",
                })
            stack = [stack[-1]]
        else:
            while len(stack) > 1:
                cand = ((stack[-2][0], stack[-2][1]), curr_pt)
                steps.append({
                    "diagonals": list(diagonals),
                    "curr": curr_pt,
                    "stack": [(s[0], s[1]) for s in stack],
                    "candidate": cand,
                    "added": None,
                    "done": False,
                    "msg": "Ten sam łańcuch: rozważana przekątna",
                })
                c = cross((x, y), stack[-1], stack[-2])
                if (side == "left" and c > 0) or (side == "right" and c < 0):
                    break
                stack.pop()
                diagonals.append(cand)
                steps.append({
                    "diagonals": list(diagonals),
                    "curr": curr_pt,
                    "stack": [(s[0], s[1]) for s in stack],
                    "candidate": None,
                    "added": cand,
                    "done": False,
                    "msg": "Ten sam łańcuch: zdjęto ze stosu i dodano przekątną",
                })

        stack.append((x, y, side))
        steps.append({
            "diagonals": list(diagonals),
            "curr": curr_pt,
            "stack": [(s[0], s[1]) for s in stack],
            "candidate": None,
            "added": None,
            "done": False,
            "msg": "Odłożono bieżący punkt na stos",
        })

    steps.append({
        "diagonals": list(diagonals),
        "curr": None,
        "stack": [],
        "candidate": None,
        "added": None,
        "done": True,
        "msg": "Zakończono ({0} przekątnych)".format(len(diagonals)),
    })

    return steps


def triangulate(polygon: List[Point]) -> Optional[List[Tuple[Point, Point]]]:
    steps = build_triangulation_steps(polygon)
    if steps is None:
        return None
    return steps[-1]["diagonals"]


def load_polygons(file_path: str = "wielokaty.json", index: Optional[int] = None) -> Any:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError("File not found: {0}".format(path))

    data = json.loads(path.read_text(encoding="utf-8"))
    polygons: List[List[Point]] = []

    for poly in data.get("polygons", []):
        points = [(float(p["x"]), float(p["y"])) for p in poly]
        if len(points) >= 3:
            polygons.append(points)

    if index is not None:
        return polygons[index]

    return polygons


def save_polygons(polygons: List[List[Point]], file_path: str = "wielokaty.json") -> None:
    payload = {
        "polygons": [[{"x": x, "y": y} for x, y in poly] for poly in polygons]
    }
    Path(file_path).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")