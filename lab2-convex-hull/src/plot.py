from generate import generate_square, generate_circle, generate_rectangle_sides, generate_square_with_diagonals
import matplotlib.pyplot as plt
import os

def plot_all_datasets(datasets, method):
    fig, axes = plt.subplots(2, 2, figsize=(12, 12))
    axes = axes.flatten()

    for i, (name, points) in enumerate(datasets.items()):
        ax = axes[i]
        
        hull = method(points)
        
        px = [p.x for p in points]
        py = [p.y for p in points]
        
        hx = [p.x for p in hull] + [hull[0].x]
        hy = [p.y for p in hull] + [hull[0].y]
        
        ax.scatter(px, py, color='dodgerblue', alpha=0.7, label='Punkty zbioru', s=30)
        
        ax.plot(hx, hy, color='crimson', linewidth=2, linestyle='-', label='Otoczka')
        ax.scatter([p.x for p in hull], [p.y for p in hull], color='darkorange', zorder=5, s=50, label='Wierzchołki otoczki')
        
        ax.set_title(name, fontsize=11, fontweight='bold')
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.grid(True, linestyle='--', alpha=0.5)
        ax.set_aspect('equal', adjustable='datalim')

    plt.tight_layout()
    plt.show()

def save_plots(datasets: dict, methods: dict, dir_name: str):
    os.makedirs(dir_name, exist_ok=True)
    
    for name, points in datasets.items():
        safe_name = name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace(":", "").replace("/", "_")
        px = [p.x for p in points]
        py = [p.y for p in points]

        plt.figure(figsize=(6, 6))
        plt.scatter(px, py, color='dodgerblue', alpha=0.7, s=30)
        plt.title(f"{name}")
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.grid(True, linestyle='--', alpha=0.5)
        plt.gca().set_aspect('equal', adjustable='datalim')
        plt.savefig(f"plots/{safe_name}_bez_otoczki.png", dpi=300, bbox_inches='tight')
        plt.close()

        for method_name, method in methods.items():
            safe_method_name = safe_name + "_" + method_name.lower().replace(" ", "_")
            hull = method(points)
            
            hx = [p.x for p in hull] + [hull[0].x] if hull else []
            hy = [p.y for p in hull] + [hull[0].y] if hull else []
            
            plt.figure(figsize=(6, 6))
            plt.scatter(px, py, color='dodgerblue', alpha=0.7, s=30)
            if hull:
                plt.plot(hx, hy, color='crimson', linewidth=2, linestyle='-')
                plt.scatter([p.x for p in hull], [p.y for p in hull], color='darkorange', zorder=5, s=50)
            plt.title(f"{name} z otoczką\nMetoda: {method_name}")
            plt.xlabel("X")
            plt.ylabel("Y")
            plt.grid(True, linestyle='--', alpha=0.5)
            plt.gca().set_aspect('equal', adjustable='datalim')
            plt.savefig(f"plots/{safe_method_name}.png", dpi=300, bbox_inches='tight')
            plt.close()
