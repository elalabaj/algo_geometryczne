import numpy as np
from point import Point
from random import uniform, random
from typing import List, Tuple
import json
import os

def generate_square(n: int, min_val: float, max_val: float) -> List[Point]:
    return [Point(uniform(min_val, max_val), uniform(min_val, max_val)) for _ in range(n)]

def generate_circle(n: int, centre: Tuple[float, float], r: float) -> List[Point]:
    t = np.random.uniform(0.0, 1.0, size=n)
    x = centre[0] + r * np.cos(2 * np.pi * t)
    y = centre[1] + r * np.sin(2 * np.pi * t)
    return [Point(float(x[i]), float(y[i])) for i in range(n)]

def generate_segment(n: int, a: Tuple[float, float], b: Tuple[float, float]) -> List[Point]:
    points = []
    ax, ay = a
    bx, by = b
    for _ in range(n):
        t = random()
        x = ax + t * (bx - ax)
        y = ay + t * (by - ay)
        points.append(Point(x, y))
    return points

def generate_rectangle_sides(n: int, corners: List[Tuple[float, float]]) -> List[Point]:
    points = []
    corners = [(float(p[0]), float(p[1])) for p in corners]
    for i in range(4):
        points.extend(generate_segment(n, corners[i], corners[(i+1) % 4]))
    return points

def generate_square_with_diagonals(n_sides: int, n_diagonals: int, corners: List[Tuple[float, float]]) -> List[Point]:
    corners = [(float(p[0]), float(p[1])) for p in corners]
    points = [Point(float(p[0]), float(p[1])) for p in corners]
    points.extend(generate_segment(n_sides, corners[0], corners[3]))
    points.extend(generate_segment(n_sides, corners[0], corners[1]))
    points.extend(generate_segment(n_diagonals, corners[0], corners[2]))
    points.extend(generate_segment(n_diagonals, corners[1], corners[3]))
    return points

def save_datasets_to_file(datasets: dict, filename: str):
    data = {}
    for name, points in datasets.items():
        data[name] = [{"x": p.x, "y": p.y} for p in points]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def load_or_generate_datasets(filename: str, count: int, size_factor: int) -> dict:
    if not os.path.exists(filename):
        datasets = {
            "Zbiór A": generate_square(count, -100, 100),
            "Zbiór B": generate_circle(count, (0.0, 0.0), 10.0),
            "Zbiór C": generate_rectangle_sides(count // 4, [(-10, -10), (-10, 10), (10, 10), (10, -10)]),
            "Zbiór D": generate_square_with_diagonals(count // 4, count // 5, [(0, 0), (0, 10), (10, 10), (10, 0)])
        }
        save_datasets_to_file(datasets, filename)
        return datasets

    with open(filename, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    datasets = {}
    for name, points_list in data.items():
        datasets[name] = [Point(p["x"], p["y"]) for p in points_list]
    return datasets
