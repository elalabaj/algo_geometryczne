from pathlib import Path
from tkinter import Tk, filedialog
from typing import Optional
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from matplotlib.widgets import Button

from triangulate import build_triangulation_steps, categorize_points, ensure_ccw, load_polygons, save_polygons

DEFAULT_FILE = Path("wielokaty.json")
EPS = 1e-9

CATEGORY_STYLES = {
    "początkowy": ("tab:green", "Początkowy"),
    "dzielący": ("tab:orange", "Dzielący"),
    "końcowy": ("tab:red", "Końcowy"),
    "łączący": ("tab:blue", "Łączący"),
    "prawidłowy": ("gold", "Prawidłowy"),
    "współliniowy": ("tab:cyan", "Współliniowy"),
}


def _cross2(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def _on_segment(p, q, r):
    return (
        min(p[0], r[0]) - EPS <= q[0] <= max(p[0], r[0]) + EPS
        and min(p[1], r[1]) - EPS <= q[1] <= max(p[1], r[1]) + EPS
    )


def _segments_intersect(p1, q1, p2, q2):
    d1, d2 = _cross2(p2, q2, p1), _cross2(p2, q2, q1)
    d3, d4 = _cross2(p1, q1, p2), _cross2(p1, q1, q2)
    if ((d1 > EPS and d2 < -EPS) or (d1 < -EPS and d2 > EPS)) and (
        (d3 > EPS and d4 < -EPS) or (d3 < -EPS and d4 > EPS)
    ):
        return True
    return (
        (abs(d1) <= EPS and _on_segment(p2, p1, q2))
        or (abs(d2) <= EPS and _on_segment(p2, q2, q1))
        or (abs(d3) <= EPS and _on_segment(p1, p2, q1))
        or (abs(d4) <= EPS and _on_segment(p1, q1, q2))
    )


def is_simple_open_chain(points):
    n = len(points)
    if n < 4:
        return True
    a, b = points[-2], points[-1]
    return not any(_segments_intersect(a, b, points[i], points[i + 1]) for i in range(n - 3))


def can_close_polygon(points):
    n = len(points)
    if n < 3:
        return False
    a, b = points[-1], points[0]
    return not any(_segments_intersect(a, b, points[i], points[i + 1]) for i in range(1, n - 2))


def _ask_save_path(initial_file: Path) -> Optional[Path]:
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.asksaveasfilename(
        title="Zapisz wielokąty do pliku JSON",
        initialdir=str(initial_file.parent.resolve()),
        initialfile=initial_file.name,
        defaultextension=".json",
        filetypes=[("Pliki JSON", "*.json"), ("Wszystkie pliki", "*.*")],
    )
    root.destroy()
    return Path(selected) if selected else None


def _ask_open_path(initial_file: Path) -> Optional[Path]:
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.askopenfilename(
        title="Wczytaj wielokąty z pliku JSON",
        initialdir=str(initial_file.parent.resolve()),
        filetypes=[("Pliki JSON", "*.json"), ("Wszystkie pliki", "*.*")],
    )
    root.destroy()
    return Path(selected) if selected else None


class PolygonGUI:
    def __init__(self, ax):
        self.ax = ax
        self.current_file = DEFAULT_FILE
        self.polygons = []
        self.active_idx = None
        self.current_points = []
        self.hover_point = None

        self.is_valid_monotone = None
        self.categories = []
        self.show_categories = False
        self.steps = []
        self.step_idx = -1
        self.status = "LPM: punkt (CCW) | PPM / Enter: zamknij | U: cofnij | R: anuluj"

        fig = self.ax.figure
        fig.canvas.mpl_connect("button_press_event", self.on_click)
        fig.canvas.mpl_connect("motion_notify_event", self.on_move)
        fig.canvas.mpl_connect("key_press_event", self.on_key)
        self.redraw()

    def _refresh_triangulation(self):
        if self.active_idx is None or not (0 <= self.active_idx < len(self.polygons)):
            self.is_valid_monotone = None
            self.categories = []
            self.steps = []
            self.step_idx = -1
            return

        poly = self.polygons[self.active_idx]
        self.categories = categorize_points(ensure_ccw(poly))
        steps = build_triangulation_steps(poly)
        if steps is None:
            self.is_valid_monotone = False
            self.steps = []
        else:
            self.is_valid_monotone = True
            self.steps = steps
        self.step_idx = -1

    def toggle_categories(self, _event=None):
        self.show_categories = not self.show_categories
        self.status = "Pokazano kategorie wierzchołków." if self.show_categories else "Ukryto kategorie wierzchołków."
        self.redraw()

    def on_move(self, event):
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            if self.hover_point is not None:
                self.hover_point = None
                self.redraw()
            return
        self.hover_point = (float(event.xdata), float(event.ydata))
        if self.current_points:
            self.redraw()

    def on_click(self, event):
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        pt = (round(float(event.xdata), 2), round(float(event.ydata), 2))

        if event.button == 1:
            if self.current_points and self.current_points[-1] == pt:
                return
            cand = self.current_points + [pt]
            if not is_simple_open_chain(cand):
                self.status = "Odrzucono: krawędź przecina istniejącą."
                self.redraw()
                return
            self.current_points = cand
            self.status = "Dodano punkt #{0}. PPM / Enter zamyka.".format(len(self.current_points))
            self.redraw()
        elif event.button == 3:
            self.close_polygon()

    def on_key(self, event):
        if event.key in ("enter", "c"):
            self.close_polygon()
        elif event.key in ("u", "backspace") and self.current_points:
            self.current_points.pop()
            self.status = "Cofnięto ostatni punkt."
            self.redraw()
        elif event.key == "r" and self.current_points:
            self.current_points.clear()
            self.status = "Anulowano bieżący wielokąt."
            self.redraw()

    def close_polygon(self):
        if len(self.current_points) < 3:
            self.status = "Wymagane co najmniej 3 punkty."
            self.redraw()
            return
        if not can_close_polygon(self.current_points):
            self.status = "Krawędź domykająca przecina wielokąt."
            self.redraw()
            return

        self.polygons.append(ensure_ccw(self.current_points))
        self.active_idx = len(self.polygons) - 1
        self.current_points.clear()
        self._refresh_triangulation()
        info = "y-monotoniczny" if self.is_valid_monotone else "nie y-monotoniczny / brak przekątnych"
        self.status = "Zamknięto W{0} ({1}).".format(self.active_idx + 1, info)
        self.redraw()

    def next_step(self, _event=None):
        if self.active_idx is None:
            self.status = "Brak zamkniętego wielokąta."
        elif not self.is_valid_monotone:
            self.status = "Wielokąt nie jest y-monotoniczny."
        elif self.step_idx + 1 < len(self.steps):
            self.step_idx += 1
            self.status = self.steps[self.step_idx]["msg"]
        else:
            self.status = "Koniec kroków."
        self.redraw()

    def all_steps(self, _event=None):
        if self.active_idx is None or not self.is_valid_monotone:
            self.status = "Brak triangulacji dla aktywnego wielokąta."
        elif self.steps:
            self.step_idx = len(self.steps) - 1
            self.status = self.steps[self.step_idx]["msg"]
        else:
            self.status = "Wielokąt ma 3 wierzchołki (brak przekątnych)."
        self.redraw()

    def reset_steps(self, _event=None):
        self.step_idx = -1
        self.status = "Zresetowano podgląd kroków."
        self.redraw()

    def save_data(self, _event=None):
        chosen = _ask_save_path(self.current_file)
        if chosen is None:
            self.status = "Anulowano zapis."
            self.redraw()
            return
        self.current_file = chosen
        save_polygons(self.polygons, str(self.current_file))
        self.status = "Zapisano {0} wielokąt(ów) do '{1}'.".format(len(self.polygons), self.current_file.name)
        self.redraw()

    def load_data(self, _event=None):
        chosen = _ask_open_path(self.current_file)
        if chosen is None:
            self.status = "Anulowano wczytywanie."
            self.redraw()
            return
        try:
            self.polygons = load_polygons(str(chosen))
        except Exception as exc:
            self.status = "Błąd odczytu '{0}': {1}".format(chosen.name, exc)
            self.redraw()
            return

        self.current_file = chosen
        self.active_idx = len(self.polygons) - 1 if self.polygons else None
        self.current_points.clear()
        self._refresh_triangulation()
        self.status = "Wczytano {0} wielokąt(ów) z '{1}'.".format(len(self.polygons), self.current_file.name)
        self.redraw()

    def clear_all(self, _event=None):
        self.polygons.clear()
        self.active_idx = None
        self.current_points.clear()
        self._refresh_triangulation()
        self.status = "Wyczyszczono."
        self.redraw()

    def redraw(self):
        xlim, ylim = self.ax.get_xlim(), self.ax.get_ylim()
        keep = not (xlim == (0.0, 1.0) and ylim == (0.0, 1.0))

        self.ax.clear()
        self.ax.grid(True, linestyle="--", alpha=0.4)
        self.ax.set_aspect("equal", adjustable="box")
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")
        if keep:
            self.ax.set_xlim(xlim)
            self.ax.set_ylim(ylim)
        else:
            self.ax.set_xlim(0, 10)
            self.ax.set_ylim(0, 10)

        for idx, poly in enumerate(self.polygons):
            active = idx == self.active_idx
            self.ax.add_patch(
                Polygon(
                    poly,
                    closed=True,
                    alpha=0.25 if active else 0.08,
                    facecolor="lightblue" if active else "lightgray",
                    edgecolor="tab:blue" if active else "gray",
                    linewidth=2 if active else 1.2,
                )
            )
            for v_idx, (x, y) in enumerate(poly):
                self.ax.scatter([x], [y], color="navy", s=45, zorder=4)
                self.ax.annotate(
                    "V{0}".format(v_idx),
                    (x, y),
                    textcoords="offset points",
                    xytext=(5, 5),
                    fontsize=8,
                    fontweight="bold",
                    color="navy",
                )

        if self.active_idx is not None and self.show_categories and self.categories:
            present_cats = []
            for x, y, cat in self.categories:
                color, label = CATEGORY_STYLES.get(cat, ("gray", cat))
                self.ax.scatter([x], [y], color=color, edgecolor="black", s=95, zorder=6)
                if (color, label) not in present_cats:
                    present_cats.append((color, label))
            if present_cats:
                handles = [
                    Line2D([0], [0], marker="o", color="w", label=lbl, markerfacecolor=col, markeredgecolor="black", markersize=7)
                    for col, lbl in present_cats
                ]
                self.ax.legend(handles=handles, loc="upper right", fontsize=8)

        if self.active_idx is not None and 0 <= self.step_idx < len(self.steps):
            st = self.steps[self.step_idx]
            is_done = bool(st.get("done", False))
            added = st.get("added")

            for p1, p2 in st["diagonals"]:
                is_just_added = (not is_done) and (added is not None) and (
                    (p1, p2) == added or (p2, p1) == added
                )
                self.ax.plot(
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
                    self.ax.plot(
                        [cx1, cx2],
                        [cy1, cy2],
                        color="magenta",
                        linestyle="-.",
                        linewidth=2.2,
                        zorder=6,
                    )

                for sx, sy in st.get("stack", []):
                    self.ax.scatter(
                        [sx],
                        [sy],
                        color="darkorange",
                        edgecolor="black",
                        s=105,
                        zorder=7,
                    )

                curr = st.get("curr")
                if curr is not None:
                    self.ax.scatter(
                        [curr[0]],
                        [curr[1]],
                        facecolors="none",
                        edgecolors="crimson",
                        s=220,
                        linewidth=2.4,
                        zorder=8,
                    )

        if self.current_points:
            xs = [p[0] for p in self.current_points]
            ys = [p[1] for p in self.current_points]
            self.ax.plot(xs, ys, marker="o", color="tab:red", linewidth=2)
            if self.hover_point is not None:
                hx, hy = self.hover_point
                ok = is_simple_open_chain(self.current_points + [(hx, hy)])
                self.ax.plot([xs[-1], hx], [ys[-1], hy], linestyle=":", color="tab:green" if ok else "crimson")

        self.ax.set_title("[{0}] {1}".format(self.current_file.name, self.status), fontsize=9.5)
        self.ax.figure.canvas.draw_idle()


def main():
    fig, ax = plt.subplots(figsize=(8.5, 7.5))
    plt.subplots_adjust(bottom=0.2)
    gui = PolygonGUI(ax)

    specs = [
        ([0.03, 0.09, 0.17, 0.05], "Zapisz JSON...", gui.save_data),
        ([0.22, 0.09, 0.17, 0.05], "Wczytaj JSON...", gui.load_data),
        ([0.41, 0.09, 0.17, 0.05], "Kategorie", gui.toggle_categories),
        ([0.60, 0.09, 0.17, 0.05], "Wyczyść", gui.clear_all),
        ([0.05, 0.02, 0.2, 0.05], "Krok", gui.next_step),
        ([0.28, 0.02, 0.2, 0.05], "Całość", gui.all_steps),
        ([0.51, 0.02, 0.2, 0.05], "Reset kroków", gui.reset_steps),
    ]

    buttons = []
    for rect, label, cb in specs:
        btn = Button(plt.axes((rect[0], rect[1], rect[2], rect[3])), label)
        btn.on_clicked(cb)
        buttons.append(btn)

    plt.show()

if __name__ == "__main__":
    main()