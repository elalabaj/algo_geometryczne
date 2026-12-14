from pathlib import Path
from tkinter import Tk, filedialog
from typing import Optional
import matplotlib.pyplot as plt
from matplotlib.widgets import Button

from intersections import (
    brute_force_all_intersections,
    brute_force_any_intersection,
    format_intersections_summary,
    generate_random_segments,
    has_x_collision,
    is_vertical,
    load_segments,
    normalize_segment,
    save_segments,
    sweep_all_intersections,
    sweep_any_intersection,
)

DEFAULT_FILE = Path("odcinki.json")


def _ask_save_path(initial_file: Path) -> Optional[Path]:
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.asksaveasfilename(
        title="Zapisz odcinki do pliku JSON",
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
        title="Wczytaj odcinki z pliku JSON",
        initialdir=str(initial_file.parent.resolve()),
        filetypes=[("Pliki JSON", "*.json"), ("Wszystkie pliki", "*.*")],
    )
    root.destroy()
    return Path(selected) if selected else None


class IntersectionsGUI:
    def __init__(self, ax):
        self.ax = ax
        self.current_file = DEFAULT_FILE
        self.segments = []
        self.pending_pt = None
        self.steps = []
        self.step_idx = -1
        self.intersections = []
        self.status = "LPM: końce odcinka | PPM: anuluj punkt"

        fig = self.ax.figure
        fig.canvas.mpl_connect("button_press_event", self.on_click)
        self.redraw()

    def _next_id(self):
        if not self.segments:
            return 0
        return max(int(s.get("id", i)) for i, s in enumerate(self.segments)) + 1

    def on_click(self, event):
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        pt = (round(float(event.xdata), 2), round(float(event.ydata), 2))

        if event.button == 1:
            if self.pending_pt is None:
                self.pending_pt = pt
                self.status = f"Wybrano początek {pt}. Kliknij drugi koniec."
            else:
                if is_vertical(self.pending_pt, pt):
                    self.status = "Odrzucono: odcinek pionowy."
                    self.pending_pt = None
                elif has_x_collision(self.segments, self.pending_pt, pt):
                    self.status = "Odrzucono: konflikt współrzędnej x końców."
                    self.pending_pt = None
                else:
                    seg = normalize_segment(self.pending_pt, pt, self._next_id())
                    self.segments.append(seg)
                    self.pending_pt = None
                    self.steps = []
                    self.step_idx = -1
                    self.intersections = []
                    self.status = f"Dodano odcinek S{seg['id']}."
            self.redraw()
        elif event.button == 3 and self.pending_pt is not None:
            self.pending_pt = None
            self.status = "Anulowano punkt."
            self.redraw()

    def gen_random(self, _event=None):
        self.pending_pt = None
        self.segments = generate_random_segments(8, 0.5, 9.5, 0.5, 9.5)
        self.steps = []
        self.step_idx = -1
        self.intersections = []
        self.status = f"Wygenerowano {len(self.segments)} odcinków."
        self.redraw()

    def run_brute(self, _event=None):
        self.intersections = brute_force_all_intersections(self.segments)
        found_any, _ = brute_force_any_intersection(self.segments)
        self.steps = []
        self.step_idx = -1
        print(f"[N^2] Czy istnieje przecięcie: {found_any}")
        print(format_intersections_summary(self.intersections))
        self.status = f"N^2: przecięć={len(self.intersections)} (istnieje={found_any})."
        self.redraw()

    def run_sweep_any(self, _event=None):
        found, first, steps = sweep_any_intersection(self.segments)
        self.steps = steps
        self.step_idx = len(steps) - 1 if steps else -1
        self.intersections = [first] if first else []
        print(f"[Zamiatanie - czy istnieje] {found}")
        if first:
            print(format_intersections_summary([first]))
        self.status = f"Zamiatanie (czy istnieje): {found}."
        self.redraw()

    def run_sweep_all(self, _event=None):
        steps, found = sweep_all_intersections(self.segments, stop_on_first=False)
        self.steps = steps
        self.step_idx = 0 if steps else -1
        self.intersections = found
        print(format_intersections_summary(found))
        self.status = self.steps[self.step_idx]["msg"] if self.steps else f"Przecięć: {len(found)}."
        self.redraw()

    def next_step(self, _event=None):
        if not self.steps:
            self.status = "Brak kroków zamiatania."
        elif self.step_idx + 1 < len(self.steps):
            self.step_idx += 1
            self.status = self.steps[self.step_idx]["msg"]
        else:
            self.status = "Koniec kroków."
        self.redraw()

    def save_data(self, _event=None):
        chosen = _ask_save_path(self.current_file)
        if chosen is None:
            self.status = "Anulowano zapis."
            self.redraw()
            return
        self.current_file = chosen
        save_segments(self.segments, str(self.current_file))
        self.status = f"Zapisano do '{self.current_file.name}'."
        self.redraw()

    def load_data(self, _event=None):
        chosen = _ask_open_path(self.current_file)
        if chosen is None:
            self.status = "Anulowano odczyt."
            self.redraw()
            return
        self.current_file = chosen
        self.segments = load_segments(str(self.current_file))
        self.pending_pt = None
        self.steps = []
        self.step_idx = -1
        self.intersections = []
        self.status = f"Wczytano {len(self.segments)} odcinków."
        self.redraw()

    def clear_all(self, _event=None):
        self.segments.clear()
        self.pending_pt = None
        self.steps = []
        self.step_idx = -1
        self.intersections = []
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

        active_ids = set()
        current_intersections = list(self.intersections)
        newly_found = None
        if 0 <= self.step_idx < len(self.steps):
            st = self.steps[self.step_idx]
            active_ids = set(st.get("active_ids", []))
            current_intersections = st.get("intersections", [])
            newly_found = st.get("newly_found")
            self.ax.axvline(st["sweep_x"], color="tab:purple", linestyle="--", linewidth=1.8)

        for seg in self.segments:
            x1, y1 = seg["p1"]
            x2, y2 = seg["p2"]
            is_act = seg["id"] in active_ids
            self.ax.plot(
                [x1, x2],
                [y1, y2],
                marker="o",
                color="tab:orange" if is_act else "tab:blue",
                linewidth=2.4 if is_act else 1.6,
            )
            self.ax.annotate(f"S{seg['id']}", ((x1 + x2) / 2, (y1 + y2) / 2), fontsize=8)

        if self.pending_pt is not None:
            self.ax.scatter([self.pending_pt[0]], [self.pending_pt[1]], color="crimson", s=60)

        for item in current_intersections:
            px, py = item["point"]
            self.ax.scatter([px], [py], color="crimson", s=70, zorder=6)

        if newly_found is not None:
            nx, ny = newly_found["point"]
            self.ax.scatter([nx], [ny], facecolors="none", edgecolors="limegreen", s=190, linewidth=2.2, zorder=7)

        self.ax.set_title(f"[{self.current_file.name}] {self.status}", fontsize=9.5)
        self.ax.figure.canvas.draw_idle()


def main():
    fig, ax = plt.subplots(figsize=(8.5, 7.5))
    plt.subplots_adjust(bottom=0.22)
    gui = IntersectionsGUI(ax)

    specs = [
        ([0.03, 0.11, 0.18, 0.05], "Losuj", gui.gen_random),
        ([0.23, 0.11, 0.18, 0.05], "Zapisz JSON...", gui.save_data),
        ([0.43, 0.11, 0.18, 0.05], "Wczytaj JSON...", gui.load_data),
        ([0.63, 0.11, 0.18, 0.05], "Wyczyść", gui.clear_all),
        ([0.03, 0.03, 0.18, 0.05], "Brutalny N^2", gui.run_brute),
        ([0.23, 0.03, 0.18, 0.05], "Czy przecina", gui.run_sweep_any),
        ([0.43, 0.03, 0.18, 0.05], "Wszystkie", gui.run_sweep_all),
        ([0.63, 0.03, 0.18, 0.05], "Następny krok", gui.next_step),
    ]

    buttons = []
    for rect, label, cb in specs:
        btn = Button(plt.axes((rect[0], rect[1], rect[2], rect[3])), label)
        btn.on_clicked(cb)
        buttons.append(btn)

    plt.show()


if __name__ == "__main__":
    main()