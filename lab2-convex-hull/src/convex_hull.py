from typing import List
from functools import cmp_to_key
import random
from point import Point, cross, dist_sq

EPSILON = 1e-8

def graham(points: List[Point]) -> List[Point]:
    points = list(set(points)) # remove duplicates

    if len(points) <= 2:
        return points

    p0 = points[0]
    for p in points:
        if p.y < p0.y or (p.y == p0.y and p.x < p0.x):
            p0 = p

    def sgn(x: float) -> int:
        if x < 0: return -1
        if x > 0: return 1
        return 0

    def compare_points(a: Point, b: Point) -> int:
        cp = cross(p0, a, b)
        if abs(cp) < EPSILON:
            return sgn(dist_sq(p0, a) - dist_sq(p0, b))
        return sgn(-cp)

    points = sorted(points, key=cmp_to_key(compare_points))

    hull = []
    hull.append(points[0]) 
    hull.append(points[1])
    for p in points[2:]:
        while len(hull) >= 2 and cross(hull[-2], hull[-1], p) <= EPSILON:
            hull.pop()
        hull.append(p)

    return hull

def jarvis(points: List[Point]) -> List[Point]:
    points = list(set(points)) # remove duplicates

    if len(points) <= 2:
        return points

    p0 = min(points, key=lambda p: (p.y, p.x))
    hull = []

    curr = p0
    while True:
        hull.append(curr)
        next_p = points[0]
        if next_p == curr: next_p = points[1]

        for p in points:
            if p == curr: continue
            cp = cross(curr, p, next_p)
            if abs(cp) < EPSILON:
                if dist_sq(curr, p) > dist_sq(curr, next_p): next_p = p
            elif cp > 0: next_p = p

        if next_p == p0: break
        curr = next_p

    return hull

from typing import List
from functools import cmp_to_key
from point import Point, cross, dist_sq

EPSILON = 1e-8

def graham_steps(points: List[Point]):
    pts = list(set(points))

    if len(pts) <= 2:
        yield pts, []
        return

    p0 = pts[0]
    for p in pts:
        if p.y < p0.y or (p.y == p0.y and p.x < p0.x):
            p0 = p

    def sgn(x: float) -> int:
        if x < 0: return -1
        if x > 0: return 1
        return 0

    def compare_points(a: Point, b: Point) -> int:
        cp = cross(p0, a, b)
        if abs(cp) < EPSILON:
            return sgn(dist_sq(p0, a) - dist_sq(p0, b))
        return sgn(-cp)

    pts = sorted(pts, key=cmp_to_key(compare_points))

    hull = [pts[0], pts[1]]
    yield list(hull), []

    for p in pts[2:]:
        while len(hull) >= 2:
            yield list(hull), [hull[-2], hull[-1], p]
            if cross(hull[-2], hull[-1], p) <= EPSILON:
                yield list(hull), [hull[-1] if len(hull)>0 else p, p]
                hull.pop()
            else:
                break
        hull.append(p)
        yield list(hull), []

    hull.append(hull[0])
    yield list(hull), []


def jarvis_steps(points: List[Point]):
    pts = list(set(points))

    if len(pts) <= 2:
        yield pts, []
        return

    p0 = min(pts, key=lambda p: (p.y, p.x))
    hull = []
    curr = p0

    while True:
        hull.append(curr)
        yield list(hull), []

        next_p = pts[0]
        if next_p == curr: next_p = pts[1]

        for p in pts:
            if p == curr: continue
            yield list(hull), [curr, p]
            cp = cross(curr, p, next_p)
            if abs(cp) < EPSILON:
                if dist_sq(curr, p) > dist_sq(curr, next_p): next_p = p
            elif cp > 0: next_p = p

        yield list(hull), [curr, next_p]
        curr = next_p
        if curr == p0: break

    
    hull.append(hull[0])
    yield list(hull), []
