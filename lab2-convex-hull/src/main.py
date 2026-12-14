from plot import plot_all_datasets, save_plots
from generate import save_datasets_to_file, load_or_generate_datasets
from convex_hull import jarvis, graham
from benchmark import run_benchmarks, plot_benchmark_results

if __name__ == "__main__":
    sizes = [100, 500, 1000, 5000, 10000]
    datasets = {}
    for size in sizes:
        data_file = f'data/datasets{size}.json'      
        size_factor = size // 100
        datasets[size] = load_or_generate_datasets(data_file, size, size_factor)

    #plot_all_datasets(datasets[1000], graham)
    #save_plots(datasets[100], {"Algorytm Grahama": graham}, "plots")
    #run_benchmarks(datasets)
    #jarvis(datasets[10000]['Zbiór B'])
    plot_benchmark_results()
