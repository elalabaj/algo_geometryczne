import time
import os
import timeit
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import csv
from typing import List
from point import Point
from convex_hull import graham, jarvis
from generate import (
    generate_square,
    generate_circle,
    generate_rectangle_sides,
    generate_square_with_diagonals
)

def benchmark_algorithm(func, points: List[Point]) -> tuple[float, int]:
    start_time = time.perf_counter()
    hull = func(points)
    end_time = time.perf_counter()
    
    elapsed_time_ms = (end_time - start_time) * 1000.0
    return elapsed_time_ms, len(hull)


def run_benchmarks(all_datasets):
    sizes = [100, 500, 1000, 5000]
    
    results = []

    for size, datasets in all_datasets.items():
        for dataset_name, points in datasets.items():
            actual_n = len(points)
            
            g_time, g_hull_len = benchmark_algorithm(graham, points)
            j_time, j_hull_len = benchmark_algorithm(jarvis, points)
            
            results.append({
                "dataset": dataset_name,
                "n": actual_n,
                "graham_time": g_time,
                "graham_hull": g_hull_len,
                "jarvis_time": j_time,
                "jarvis_hull": j_hull_len
            })
            print(f"Zakończono: {dataset_name} | N = {actual_n}")

    csv_filename = "benchmark_results.csv"
    with open(csv_filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["dataset", "n", "graham_time", "graham_hull", "jarvis_time", "jarvis_hull"])
        writer.writeheader()
        writer.writerows(results)
    print(f"\nWyniki zapisane do pliku CSV: {csv_filename}")


def load_benchmark_data(filename="benchmark_results.csv"):
    data = {}
    with open(filename, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dataset = row["dataset"]
            if dataset not in data:
                data[dataset] = {"n": [], "graham_time": [], "jarvis_time": []}
            
            data[dataset]["n"].append(int(row["n"]))
            data[dataset]["graham_time"].append(float(row["graham_time"]))
            data[dataset]["jarvis_time"].append(float(row["jarvis_time"]))
    return data

def plot_benchmark_results():
    data = load_benchmark_data()
    
    os.makedirs("plots_benchmark", exist_ok=True)
    
    for dataset_name, values in data.items():
        n_vals = values["n"]
        graham_times = values["graham_time"]
        jarvis_times = values["jarvis_time"]
        
        plt.figure(figsize=(7, 5))
        
        plt.plot(n_vals, graham_times, marker='o', linestyle='-', color='dodgerblue', label='Graham ($O(N \\log N)$)')
        plt.plot(n_vals, jarvis_times, marker='s', linestyle='--', color='crimson', label='Jarvis ($O(N \\cdot H)$)')
        
        ax = plt.gca()
        ax.xaxis.set_major_locator(MultipleLocator(1000))
        plt.xlim(-100, 10200)
        
        plt.title(f"Porównanie czasu działania: {dataset_name}", fontsize=11, fontweight='bold')
        plt.xlabel('Liczba punktów ($N$)', fontsize=10)
        plt.ylabel('Czas [ms]', fontsize=10)
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.legend(fontsize=9)
        plt.tight_layout()
        
        safe_name = dataset_name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("+", "i").replace("/", "_")
        output_img = os.path.join("plots_benchmark", f"benchmark_{safe_name}.png")
        
        plt.savefig(output_img, dpi=300, bbox_inches='tight')
        print(f"Zapisano wykres: {output_img}")
        
        plt.show()
