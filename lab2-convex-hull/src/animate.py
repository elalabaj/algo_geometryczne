import os
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from typing import List
from point import Point
from generate import generate_square
from convex_hull import graham_steps, jarvis_steps

def create_animation(points: List[Point], steps_generator, title: str, filename: str):
    steps = list(steps_generator(points))
    
    fig, ax = plt.subplots(figsize=(7, 7))
    
    all_x = [p.x for p in points]
    all_y = [p.y for p in points]
    
    def update(frame):
        ax.clear()
        ax.set_xlim(min(all_x) - 10, max(all_x) + 10)
        ax.set_ylim(min(all_y) - 10, max(all_y) + 10)
        
        hull, current_edge = steps[frame]
        
        ax.scatter(all_x, all_y, color='dodgerblue', s=40, zorder=2, label='Punkty zbioru')
        
        if len(current_edge) == 2:
            hx = [current_edge[0].x, current_edge[1].x]
            hy = [current_edge[0].y, current_edge[1].y]
            ax.plot(hx, hy, color='darkorange', linewidth=2.5, linestyle='--', zorder=3, label='Rozpatrywany odcinek')
            ax.scatter(hx, hy, color='darkorange', s=60, zorder=4)
        elif len(current_edge) == 3:
            hx = [current_edge[0].x, current_edge[1].x, current_edge[2].x]
            hy = [current_edge[0].y, current_edge[1].y, current_edge[2].y]
            ax.plot(hx[:2], hy[:2], color='darkorange', linewidth=2, linestyle='--', zorder=3, label='Sprawdzana krawędź')
            ax.scatter([current_edge[2].x], [current_edge[2].y], color='crimson', s=60, zorder=4, label='Testowany punkt')

        if len(hull) > 1:
            hx = [p.x for p in hull]
            hy = [p.y for p in hull]
            ax.plot(hx, hy, color='forestgreen', linewidth=2, zorder=3, label='Otoczka wypukła')
            
        if len(hull) > 0:
            hx = [p.x for p in hull]
            hy = [p.y for p in hull]
            ax.scatter(hx, hy, color='crimson', s=70, zorder=5, label='Wierzchołki otoczki')

        ax.set_title(f"{title} (Krok {frame + 1}/{len(steps)})", fontsize=11, fontweight='bold')
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        ax.grid(True, linestyle='--', alpha=0.5)

    ani = animation.FuncAnimation(fig, update, frames=len(steps), interval=400, repeat=True)
    
    os.makedirs("gifs", exist_ok=True)
    output_path = os.path.join("gifs", filename)
    ani.save(output_path, writer='pillow', fps=3)
    plt.close(fig)
    print(f"Zapisano animację: {output_path}")

if __name__ == "__main__":
    points = generate_square(10, -50.0, 50.0)
    
    create_animation(points, graham_steps, "Algorytm Grahama", "graham_animation.gif")
    
    create_animation(points, jarvis_steps, "Algorytm Jarvisa", "jarvis_animation.gif")
