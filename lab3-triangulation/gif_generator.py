from pathlib import Path
from typing import List, Optional, Tuple
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Polygon as MplPolygon

from triangulate import build_triangulation_steps, ensure_ccw, load_polygons

Point = Tuple[float, float]


def save_triangulation_gif(
    polygon: List[Point],
    out_path: str = "triangulacja.gif",
    interval_ms: int = 600,
    fps: int = 2,
    xlim: Optional[Tuple[float, float]] = None,
    ylim: Optional[Tuple[float, float]] = None,
) -> Optional[str]:
    """
    Generuje animowany plik GIF z kroków triangulacji wielokąta y-monotonicznego.
    Zwraca ścieżkę do zapisanego pliku lub None, jeśli wielokąt nie jest y-monotoniczny.
    """
    steps = build_triangulation_steps(polygon)
    if not steps:
        return None

    ccw_poly = ensure_ccw(polygon)
    xs = [p[0] for p in ccw_poly]
    ys = [p[1] for p in ccw_poly]

    if xlim is None:
        pad_x = max((max(xs) - min(xs)) * 0.12, 0.5)
        xlim = (min(xs) - pad_x, max(xs) + pad_x)
    if ylim is None:
        pad_y = max((max(ys) - min(ys)) * 0.12, 0.5)
        ylim = (min(ys) - pad_y, max(ys) + pad_y)

    fig, ax = plt.subplots(figsize=(7, 7))

    def draw_frame(frame_idx: int):
        ax.clear()
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_xlabel("X")
        ax.set_ylabel("Y")

        ax.add_patch(
            MplPolygon(
                ccw_poly,
                closed=True,
                alpha=0.25,
                facecolor="lightblue",
                edgecolor="tab:blue",
                linewidth=2,
            )
        )

        for v_idx, (vx, vy) in enumerate(ccw_poly):
            ax.scatter([vx], [vy], color="navy", s=45, zorder=4)
            ax.annotate(
                "V{0}".format(v_idx),
                (vx, vy),
                textcoords="offset points",
                xytext=(5, 5),
                fontsize=8,
                fontweight="bold",
                color="navy",
            )

        st = steps[frame_idx]
        is_done = bool(st.get("done", False))
        added = st.get("added")

        for p1, p2 in st["diagonals"]:
            is_just_added = (not is_done) and (added is not None) and (
                (p1, p2) == added or (p2, p1) == added
            )
            ax.plot(
                [p1[0], p2[0]],
                [p1[1], p2[1]],
                color="limegreen" if is_just_added else "crimson",
                linestyle="--",
                linewidth=2.3 if is_just_added else 1.6,
                zorder=5 if is_just_added else 4,
            )

        if not is_done:
            cand = st.get("candidate")
            if cand is not None:
                (cx1, cy1), (cx2, cy2) = cand
                ax.plot(
                    [cx1, cx2],
                    [cy1, cy2],
                    color="magenta",
                    linestyle="-.",
                    linewidth=2.2,
                    zorder=6,
                )

            for sx, sy in st.get("stack", []):
                ax.scatter(
                    [sx],
                    [sy],
                    color="darkorange",
                    edgecolor="black",
                    s=105,
                    zorder=7,
                )

            curr = st.get("curr")
            if curr is not None:
                ax.scatter(
                    [curr[0]],
                    [curr[1]],
                    facecolors="none",
                    edgecolors="crimson",
                    s=220,
                    linewidth=2.4,
                    zorder=8,
                )

        ax.set_title("Krok {0}/{1}: {2}".format(frame_idx + 1, len(steps), st["msg"]), fontsize=9.5)

    anim = FuncAnimation(fig, draw_frame, frames=len(steps), interval=interval_ms, repeat=False)
    target = str(Path(out_path))
    anim.save(target, writer=PillowWriter(fps=fps))
    plt.close(fig)
    return target


def generate_gif_from_json(
    json_path: str = "wielokaty.json",
    polygon_index: int = 0,
    out_path: str = "triangulacja.gif",
    fps: int = 2,
) -> Optional[str]:
    """Wczytuje wielokąt o podanym indeksie z pliku JSON i zapisuje animację jego triangulacji."""
    poly = load_polygons(json_path, index=polygon_index)
    return save_triangulation_gif(poly, out_path=out_path, fps=fps)


if __name__ == "__main__":
    #for name in ["zygzak", "same_przekatne", "lewy_wklesly"]:
    for name in ["wspolniowy_trokat", "lewy_lancuch"]:
        result = generate_gif_from_json(
            json_path=f"test_polygons/{name}.json",
            polygon_index=0,
            out_path=f"gifs/{name}.gif",
            fps=2,
        )
    
        if result:
            print("Zapisano animację do: {0}".format(result))
        else:
            print("Wybrany wielokąt nie jest y-monotoniczny.")