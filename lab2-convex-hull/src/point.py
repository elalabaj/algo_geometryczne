from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: float
    y: float

    def __repr__(self):
        return f'({self.x}, {self.y})'

def cross(a: Point, b: Point, c: Point) -> float:
    return a.x*b.y + a.y*c.x + b.x*c.y - b.y*c.x - c.y*a.x - a.y*b.x  

def dist_sq(a: Point, b: Point) -> float:
    return (a.x - b.x)**2 + (a.y - b.y)**2

