import pandas as pd
from scipy.stats import wilcoxon, shapiro, kruskal, mannwhitneyu
import matplotlib.pyplot as plt
import os
import numpy as np
import seaborn as sns

# TikZ-style fonts
plt.rcParams.update({
    "font.family": "serif",
    "mathtext.fontset": "cm",
    "mathtext.rm": "serif",
})

# TikZ/PGFPlots color palette
TIKZ_COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728",
    "#9467bd", "#8c564b", "#e377c2", "#7f7f7f",
    "#bcbd22", "#17becf"
]

LINE_STYLES = ["-", "--", "-.", ":"]
MARKERS = ["o", "s", "D", "^", "v", "x", "*"]
FIGURE_SIZE = (4, 3)

# LaTeX PGF backend
plt.rcParams.update({
    "pgf.texsystem": "pdflatex",
    "font.family": "serif",
    "text.usetex": True,
    "pgf.rcfonts": False,
})



def display_stats_table(instances):
    
    rows = []

    for inst in instances:
        rows.append({
            "instance": f"{inst.dataset}/{inst.id}",
            "#aisles": inst.aisles_count,
            "#orders": inst.orders_count,
            "#items": inst.items_count,
            "LB": inst.wave_size_lb,
            "UB": inst.wave_size_ub,
            "mean_aisle_capacity": inst.mean_aisle_capacity,
            "mean_order_size": inst.mean_order_size,
            "mean_items_per_aisle": inst.mean_items_per_aisle,
            "mean_items_per_order": inst.mean_items_per_order,
        })

    df = pd.DataFrame(rows)
    df = df.round(2)

    return df



def display_best_results(instances):

    rows = []

    for inst in instances:
        rows.append({
            "instance": f"{inst.dataset}/{inst.id}",
            "best_result": inst.best_result,
            "greedy_result": inst.greedy_result,
            "greedy_exec_time": inst.greedy_exec_time
        })

    df = pd.DataFrame(rows)

    return df.round(2)


def display_experiment_1_1(experiments):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "encoding": exp.parameters["encoding"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    summary = (
        df.groupby(["instance", "encoding"])
        .agg(
            mean_objective=("objective_value", "mean"),
            std_objective=("objective_value", "std"),

            mean_time=("execution_time", "mean"),
            std_time=("execution_time", "std"),

        )
        .reset_index()
    )

    # Nueva columna para p-values del test de Shapiro–Wilk
    summary["obj_shapiro_p"] = None
    summary["time_shapiro_p"] = None

    # Aplicar Shapiro–Wilk por grupo
    for idx, row in summary.iterrows():
        instance = row["instance"]
        # algorithm = row["algorithm"]
        crossover = row["encoding"]

        # Extraer valores del grupo correspondiente
        obj_vals = df[
            (df["instance"] == instance) &
            # (df["algorithm"] == algorithm) &
            (df["encoding"] == crossover)
        ]["objective_value"].values

        time_vals = df[
            (df["instance"] == instance) &
            # (df["algorithm"] == algorithm) &
            (df["encoding"] == crossover)
        ]["execution_time"].values

        # Shapiro requiere al menos 3 valores
        if len(obj_vals) >= 3:
            _, obj_p = shapiro(obj_vals)
            _, time_p = shapiro(time_vals)
        else:
            obj_p = None
            time_p = None
        
        summary.at[idx, "obj_shapiro_p"] = round(obj_p, 4)
        summary.at[idx, "time_shapiro_p"] = round(time_p, 4)

    summary = summary.round(4)

    return summary



def display_experiment_1_1_wilcoxon(experiments, mannwhitneyu_test=False):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "encoding": exp.parameters["encoding"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    results = []

    # calcular p-values comparando operadores de crossover por instancia y algoritmo
    for (instance, algorithm), group in df.groupby(["instance", "algorithm"]):

        obj_subset_vals = group[group["encoding"] == "binary"]["objective_value"].values
        obj_binary_vals = group[group["encoding"] == "subset"]["objective_value"].values

        time_subset_vals = group[group["encoding"] == "binary"]["execution_time"].values
        time_binary_vals = group[group["encoding"] == "subset"]["execution_time"].values

        if len(obj_subset_vals) == len(obj_binary_vals) and len(obj_subset_vals) > 0:
            if mannwhitneyu_test:
                _, obj_p = mannwhitneyu(obj_subset_vals, obj_binary_vals)
                _, time_p = mannwhitneyu(time_subset_vals, time_binary_vals)
            else:
                _, obj_p = wilcoxon(obj_subset_vals, obj_binary_vals)
                _, time_p = wilcoxon(time_subset_vals, time_binary_vals)
        else:
            obj_p = None
            time_p = None

        results.append({
            "instance": instance,
            "algorithm": algorithm,
            "obj_wilcoxon_p": obj_p,
            "time_wilcoxon_p": time_p
        })

    return pd.DataFrame(results).round(4)



def display_experiment_1_2(experiments):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "crossover_type": exp.parameters["crossover_type"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    summary = (
        df.groupby(["instance", "algorithm", "crossover_type"])
        .agg(
            mean_objective=("objective_value", "mean"),
            std_objective=("objective_value", "std"),
            max_objective=("objective_value", "max"),
            mean_time=("execution_time", "mean"),
            std_time=("execution_time", "std"),
            max_time=("execution_time", "max")
        )
        .reset_index()
    )

    # Nueva columna para p-values del test de Shapiro–Wilk
    summary["obj_shapiro_p"] = None
    summary["time_shapiro_p"] = None

    # Aplicar Shapiro–Wilk por grupo
    for idx, row in summary.iterrows():
        instance = row["instance"]
        algorithm = row["algorithm"]
        crossover = row["crossover_type"]

        # Extraer valores del grupo correspondiente
        obj_vals = df[
            (df["instance"] == instance) &
            (df["algorithm"] == algorithm) &
            (df["crossover_type"] == crossover)
        ]["objective_value"].values

        time_vals = df[
            (df["instance"] == instance) &
            (df["algorithm"] == algorithm) &
            (df["crossover_type"] == crossover)
        ]["execution_time"].values

        # Shapiro requiere al menos 3 valores
        if len(obj_vals) >= 3:
            _, obj_p = shapiro(obj_vals)
            _, time_p = shapiro(time_vals)
        else:
            obj_p = None
            time_p = None
        
        summary.at[idx, "obj_shapiro_p"] =round(obj_p, 4)
        summary.at[idx, "time_shapiro_p"] = round(time_p, 4)

    return summary.round(4)





def display_experiment_1_2_wilcoxon(experiments, mannwhitneyu_test=False):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "crossover_type": exp.parameters["crossover_type"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    results = []

    # calcular p-values comparando operadores de crossover por instancia y algoritmo
    for (instance, algorithm), group in df.groupby(["instance", "algorithm"]):

        obj_default_vals = group[group["crossover_type"] == "default"]["objective_value"].values
        obj_order_union_vals = group[group["crossover_type"] == "order_union"]["objective_value"].values

        time_default_vals = group[group["crossover_type"] == "default"]["execution_time"].values
        time_order_union_vals = group[group["crossover_type"] == "order_union"]["execution_time"].values

        if len(obj_default_vals) == len(obj_order_union_vals) and len(obj_default_vals) > 0:
            if mannwhitneyu_test:
                _, obj_p = mannwhitneyu(obj_default_vals, obj_order_union_vals)
                _, time_p = mannwhitneyu(time_default_vals, time_order_union_vals)
            else:
                _, obj_p = wilcoxon(obj_default_vals, obj_order_union_vals)
                _, time_p = wilcoxon(time_default_vals, time_order_union_vals)
        else:
            print(f"Warning: Unequal lengths for instance {instance} and algorithm {algorithm}. Skipping Wilcoxon test. Lengths: obj_default={len(obj_default_vals)}, obj_order_union={len(obj_order_union_vals)}")
            obj_p = None
            time_p = None

        results.append({
            "instance": instance,
            "algorithm": algorithm,
            "obj_wilcoxon_p": obj_p,
            "time_wilcoxon_p": time_p
        })

    return pd.DataFrame(results).round(4)




def display_experiment_1_3(experiments, generations=None):
    rows = []

    for exp in experiments:
        if generations is not None and exp.parameters["generations"] != generations:
            continue
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "start": exp.parameters["start"],
            "generations": exp.parameters["generations"],
            "run": exp.run_id,
            "final_objective_value": exp.objective_value,
            "total_execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    # Agrupar por las columnas especificadas y calcular el promedio de las métricas        
    group_cols = ["instance", "algorithm", "start"]
    if generations is None:
        group_cols.append("generations")
    metrics = ["final_objective_value", "total_execution_time"]
    
    df_grouped = df.groupby(group_cols)[metrics].mean().reset_index()

    return df_grouped



def display_experiment_1_4_wilcoxon(experiments, mannwhitneyu_test=False):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    results = []

    # calcular p-values comparando operadores de crossover por instancia y algoritmo
    for instance, group in df.groupby(["instance"]):

        obj_gGA_vals = group[group["algorithm"] == "gGA"]["objective_value"].values
        obj_ssGA_vals = group[group["algorithm"] == "ssGA"]["objective_value"].values

        time_gGA_vals = group[group["algorithm"] == "gGA"]["execution_time"].values
        time_ssGA_vals = group[group["algorithm"] == "ssGA"]["execution_time"].values
        if len(obj_gGA_vals) == len(obj_ssGA_vals) and len(obj_gGA_vals) > 0:
            if mannwhitneyu_test:
                _, obj_p = mannwhitneyu(obj_gGA_vals, obj_ssGA_vals)
                _, time_p = mannwhitneyu(time_gGA_vals, time_ssGA_vals)
            else:
                _, obj_p = wilcoxon(obj_gGA_vals, obj_ssGA_vals)
                _, time_p = wilcoxon(time_gGA_vals, time_ssGA_vals)
        else:
            obj_p = None
            time_p = None

        results.append({
            "instance": instance,
            "obj_wilcoxon_p": obj_p,
            "time_wilcoxon_p": time_p,
            "ssGA_obj_improvement (%)": ( (obj_ssGA_vals.mean()/obj_gGA_vals.mean() - 1) * 100 ),
            "ssGA_time_improvement (%)": ( -(time_ssGA_vals.mean()/time_gGA_vals.mean() - 1) * 100 )

        })

    return pd.DataFrame(results).round(4)




def plot_evolution_start_conf(experiments, instance=None, algorithm=None, start=None):
    rows = []
    
    for exp in experiments:
        obj = exp.objective_value or 0
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "start": exp.parameters["start"],
            "generations": exp.parameters["generations"],
            "run": exp.run_id,
            "objective_value": obj / exp.instance.best_result * 100
        })

    df = pd.DataFrame(rows)

    # Optional filtering
    if instance:
        df = df[df["instance"] == instance]
    if algorithm:
        df = df[df["algorithm"] == algorithm]
    if start:
        df = df[df["start"] == start]

    group_cols = ["instance", "algorithm", "start", "generations"]
    
    # Agregamos el cálculo de la media, mínimo y máximo
    df = df.groupby(group_cols)["objective_value"].agg(
        mean_objective="mean",
        std_objective="std",
    ).reset_index()
    
    df = df.sort_values(["start", "algorithm"], ascending=True)

    plt.figure(figsize=FIGURE_SIZE)

    MARKER_MAP = {"gGA": "s", "ssGA": "o"}
    LINESTYLE_MAP = {"warm": "-", "random": "--"}

    for idx, ((inst, st, algo), group) in enumerate(df.groupby(["instance", "start", "algorithm"])):
        group = group.sort_values("generations")
        label = f"{st} start | {algo}"
        color = TIKZ_COLORS[idx % len(TIKZ_COLORS)]
        x = group["generations"]

        # Banda min-max con el color correspondiente a la línea
        plt.fill_between(
            x,
            group["mean_objective"] - group["std_objective"],
            group["mean_objective"] + group["std_objective"],
            color=color,
            alpha=0.1
            # label=f"{label} (±std)"
        )

        # Línea de la media
        plt.plot(
            x,
            group["mean_objective"],
            marker=MARKER_MAP.get(algo, "o"),
            linestyle=LINESTYLE_MAP.get(st, "-"),
            color=color,
            linewidth=1.2,
            markersize=6,
            label=label
        )

    plt.title(r"Instance " + instance if instance else "")
    plt.xlabel(r"Generations")
    plt.ylabel(r"Objective Value (\%) ± std")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(fontsize=10)

    os.makedirs("figures", exist_ok=True)

    # Build filename
    fname = "figures/evolution"
    if instance: fname += f"_{instance.replace('/', '-')}"
    if algorithm: fname += f"_{algorithm}"
    if start: fname += f"_{start}"
    fname += ".pgf"

    # Save PGF
    plt.savefig(fname, bbox_inches="tight")
    plt.show()


def display_wilcoxon_test(experiments):

    df = pd.DataFrame([
        {
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "encoding": exp.parameters["encoding"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time
        }
        for exp in experiments
    ])
    
    results = []

    for (instance, algorithm), group in df.groupby(["instance", "algorithm"]):

        # separar valores por compared_parameter
        subset_vals = group[group["encoding"] == "subset"]["objective_value"].values
        binary_vals = group[group["encoding"] == "binary"]["objective_value"].values

        # asegurar que hay pares
        if len(subset_vals) == len(binary_vals) and len(subset_vals) > 0:
            stat, p = wilcoxon(subset_vals, binary_vals)
            results.append({
                "instance": instance,
                "algorithm": algorithm,
                "wilcoxon_stat": stat,
                "p_value": p
                # p < 0.05 → diferencia significativa
                # p ≥ 0.05 → no hay evidencia suficiente
            })
    
    results_df = pd.DataFrame(results)
    return results_df.round(4)



def display_shapiro_test_exp_1_1(experiments):

    df = pd.DataFrame([
        {
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "encoding": exp.parameters["encoding"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time
        }
        for exp in experiments
    ])
    
    results = []

    for (instance, algorithm), group in df.groupby(["instance", "algorithm"]):

        subset_vals = group[group["encoding"] == "subset"]["objective_value"].values
        binary_vals = group[group["encoding"] == "binary"]["objective_value"].values

        # Shapiro requires at least 3 values
        if len(subset_vals) >= 3:
            stat_subset, p_subset = shapiro(subset_vals)
        else:
            stat_subset, p_subset = None, None

        if len(binary_vals) >= 3:
            stat_binary, p_binary = shapiro(binary_vals)
        else:
            stat_binary, p_binary = None, None

        results.append({
            "instance": instance,
            "algorithm": algorithm,
            "subset_stat": stat_subset,
            "subset_p": p_subset,
            "binary_stat": stat_binary,
            "binary_p": p_binary
        })
    
    return pd.DataFrame(results).round(4)



def display_experiment_2(experiments, group_by=["instance", "pop_size", "cx_prob", "mut_prob"]):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "cx_prob": exp.parameters["crossover_rate"],
            "mut_prob": exp.parameters["mutation_rate"],
            "pop_size": exp.parameters["population_size"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    summary = (
        df.groupby(group_by)
        .agg(
            mean_objective=("objective_value", "mean"),
            max_objective=("objective_value", "max"),
            mean_time=("execution_time", "mean"),
        )
        .reset_index()
    )

    # eficiencia
    summary["efficiency (%obj/time)"] = (
        (summary["mean_objective"] / exp.instance.best_result * 100) 
        / summary["mean_time"]
    )

    # columna para p-values del test de Shapiro–Wilk
    summary["shapiro_p"] = None

    # aplicar shapiro por cada combinación group_by
    for idx, row in summary.iterrows():

        # construir máscara dinámica según group_by
        mask = pd.Series([True] * len(df))
        for col in group_by:
            mask &= (df[col] == row[col])

        vals = df.loc[mask, "objective_value"].values

        # Shapiro requiere al menos 3 valores
        if len(vals) >= 3:
            stat, p = shapiro(vals)
        else:
            p = None

        summary.at[idx, "shapiro_p"] = round(p, 4)

    return summary.round(4)




def display_kruskal_exp_2(experiments, group_by=["pop_size", "cx_prob", "mut_prob"]):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "cx_prob": exp.parameters["crossover_rate"],
            "mut_prob": exp.parameters["mutation_rate"],
            "pop_size": exp.parameters["population_size"],
            "run": exp.run_id,
            "objective_value": exp.objective_value,
            "execution_time": exp.execution_time,
        })

    df = pd.DataFrame(rows)

    results = []

    # agrupar por instancia
    for instance, group in df.groupby("instance"):

        # agrupar por combinaciones de parámetros
        obj_combos = []
        time_combos = []

        for combo, sub in group.groupby(group_by):
            obj_vals = sub["objective_value"].values
            if len(obj_vals) > 0:
                obj_combos.append(obj_vals)
            time_vals = sub["execution_time"].values
            if len(time_vals) > 0:
                time_combos.append(time_vals)

        # aplicar Kruskal–Wallis si hay al menos 2 grupos
        if len(obj_combos) >= 2:
            _, obj_p = kruskal(*obj_combos)
        if len(time_combos) >= 2:
            _, time_p = kruskal(*time_combos)

        else:
            p = None

        results.append({
            "instance": instance,
            "num_combinations": len(obj_combos),
            "obj_kruskal_p": round(obj_p, 4),
            "time_kruskal_p": round(time_p, 4)
        })

    return pd.DataFrame(results)



def display_evaluation_experiment(experiments, shapiro_test=True, algorithm="ssGA", obj_percentage=False):

    rows = []

    for exp in experiments:
        if obj_percentage:
            factor = 100.0 / exp.instance.best_result
        else:
            factor = 1.0

        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "run": exp.run_id,
            f"{algorithm}_result": exp.objective_value * factor,
            "greedy_result": exp.instance.greedy_result * factor,
            # "best_result": exp.instance.best_result,
            "execution_time": exp.execution_time,
            "generations": exp.parameters["generations"]
        })

    df = pd.DataFrame(rows)

    summary = (
        df.groupby(["instance", "generations"])
        .agg(
            mean_objective=(f"{algorithm}_result", "mean"),
            max_objective=(f"{algorithm}_result", "max"),
            min_objective=(f"{algorithm}_result", "min"),
            # best_result=("best_result", "first"),
            std_objective=(f"{algorithm}_result", "std"),
            greedy_result=("greedy_result", "first"),
            mean_time=("execution_time", "mean"),
            # max_time=("execution_time", "max"),
            # std_time=("execution_time", "std"),
        )
        .reset_index()
    )

    if shapiro_test:
        # columnas para p-values del test de Shapiro–Wilk
        summary["obj_shapiro_p"] = None
        # summary["time_shapiro_p"] = None

        # aplicar Shapiro–Wilk por instancia
        for idx, row in summary.iterrows():
            instance = row["instance"]
            generations = row["generations"]

            obj_vals = df[(df["instance"] == instance) & (df["generations"] == generations)][f"{algorithm}_result"].values
            time_vals = df[(df["instance"] == instance) & (df["generations"] == generations)]["execution_time"].values

            if len(obj_vals) >= 3:
                _, obj_p = shapiro(obj_vals)
                _, time_p = shapiro(time_vals)
            else:
                obj_p = None
                time_p = None

            summary.at[idx, "obj_shapiro_p"] = obj_p
            summary.at[idx, "time_shapiro_p"] = time_p

    return summary



def wilcoxon_greedy_vs_ssga(experiments):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "run": exp.run_id,
            "ssGA_result": exp.objective_value,
            "greedy_result": exp.instance.greedy_result,
        })

    df = pd.DataFrame(rows)

    results = []

    for instance, group in df.groupby("instance"):

        ssga_vals = group["ssGA_result"].values
        greedy_val = group["greedy_result"].iloc[0]

        # vector constante del greedy
        greedy_vec = [greedy_val] * len(ssga_vals)

        # Wilcoxon requiere al menos 1 par
        if len(ssga_vals) >= 1:
            _, p = wilcoxon(ssga_vals, greedy_vec)
        else:
            p = None

        results.append({
            "instance": instance,
            "greedy": greedy_val,
            "ssga_mean": ssga_vals.mean(),
            "ssga_max": ssga_vals.max(),
            "wilcoxon_greedy_vs_all": p
        })

    return pd.DataFrame(results)



def display_comparison_greedy_best_ssga(experiments):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "run": exp.run_id,
            "ssGA_result": exp.objective_value,
            "greedy_result": exp.instance.greedy_result,
            "best_result": exp.instance.best_result,
        })

    df = pd.DataFrame(rows)

    summary = (
        df.groupby(["instance"])
        .agg(
            mean_objective=("ssGA_result", "mean"),
            greedy_result=("greedy_result", "first"),
            best_result=("best_result", "first"),
        )
        .reset_index()
    )


    summary["improvement_over_greedy (%)"] = (summary["mean_objective"]/summary["greedy_result"] - 1) * 100.0
    summary["GAP_to_best_result (%)"] = (summary["best_result"]/summary["mean_objective"] - 1) * 100.0


    return summary.round(4)


def build_final_comparison_table(experiments):

    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "run": exp.run_id,
            "objective": exp.objective_value,
            "time": exp.execution_time,
            "greedy_result": exp.instance.greedy_result,
        })

    df = pd.DataFrame(rows)

    results = []

    for instance, group in df.groupby("instance"):

        obj_vals = group["objective"].values
        time_vals = group["time"].values

        greedy = group["greedy_result"].iloc[0]

        # normality test on objective values
        if len(obj_vals) >= 3:
            _, shapiro_p = shapiro(obj_vals)
        else:
            shapiro_p = np.nan

        # paired Wilcoxon: ssGA runs vs constant greedy value
        greedy_vec = np.full(len(obj_vals), greedy)

        try:
            _, wilcoxon_p = wilcoxon(obj_vals, greedy_vec)
        except ValueError:
            wilcoxon_p = np.nan

        mean_obj = obj_vals.mean()
        mean_time = time_vals.mean()

        improvement = 100.0 * (mean_obj / greedy - 1.0)

        results.append({
            "instance": instance,
            "mean obj": mean_obj,
            "mean time (s)": mean_time,
            "Shapiro p": shapiro_p,
            "greedy obj": greedy,
            "Δ over greedy (%)": improvement,
            "Wilcoxon p": wilcoxon_p,
        })

    return pd.DataFrame(results)


def to_latex(df, float_format="2f", caption=None, label=None):

    # float_format:
    #       1e → notación científica con 1 decimal
    #       2f → float 2 decimales

    latex = df.to_latex(index=False, float_format=f"%.{float_format}", caption=caption, label=label)
    print(latex)



def plot_evaluation_evolution(experiments, instances):

    if not isinstance(experiments[0], list):
        experiments = [experiments]
    
    fig, axes = plt.subplots(
        1,
        len(instances),
        figsize=(3.0 * len(instances), 2.0),
        sharey=True
        )
    
    # Asegurar que axes sea iterable incluso si es una sola instancia
    if len(instances) == 1:
        axes = [axes]

    for ax, instance in zip(axes, instances):
        for i, exps in enumerate(experiments):

            algorithm = exps[0].algorithm
            summary = display_evaluation_experiment(exps, shapiro_test=False, algorithm=algorithm, obj_percentage=True)

            df = summary[summary["instance"] == instance].copy()
            df = df.sort_values("generations")

            x = df["generations"]

            # Promedio
            ax.plot(
                x,
                df["mean_objective"],
                color=TIKZ_COLORS[i%len(TIKZ_COLORS)],
                linewidth=2,
                marker="o",
                label=f"{algorithm} mean"
            )

            # Banda min-max
            ax.fill_between(
                x,
                df["mean_objective"] - df["std_objective"],
                df["mean_objective"] + df["std_objective"],
                color=TIKZ_COLORS[i%len(TIKZ_COLORS)],
                alpha=0.2,
                label="± std range"
            )

        # Greedy
        greedy_value = df["greedy_result"].iloc[0]
        ax.axhline(
            y=greedy_value,
            color=TIKZ_COLORS[len(experiments)%len(TIKZ_COLORS)],
            linestyle="--",
            linewidth=2,
            label="Greedy"
        )

        ax.set_title(f"Instance {instance}", fontsize=13)
        ax.set_xlabel(r"Generations", fontsize=10)
        ax.set_ylabel(r"Objective Value (\%) ± std", fontsize=10)

        ax.set_xticks([20, 50, 80, 110])
        ax.set_yticks(range(50, 100, 10))
        
        ax.grid(True, linestyle="--", alpha=0.5)

    # Extraer los elementos de la leyenda del primer eje y mostrarlos una sola vez de forma global
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(0.5, -0.3), ncol=5, fontsize=11)

    # plt.tight_layout()
    
    os.makedirs("figures", exist_ok=True)
    fname = "figures/evaluation_evolution_all_instances.pgf"
    
    plt.savefig(fname, bbox_inches="tight")
    plt.show()

def plot_heatmap_experiment_2(experiments, best_exps={}):
    rows = []

    for exp in experiments:
        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "instance_id": exp.instance.id,  # Para buscar fácil en best_exps
            "pop_size": exp.parameters["population_size"],
            "cx_prob": exp.parameters["crossover_rate"],
            "mut_prob": exp.parameters["mutation_rate"],
            "objective_pct": (
                exp.objective_value / exp.instance.best_result * 100
            )
        })

    df = pd.DataFrame(rows)

    summary = (
        df.groupby(
            ["instance", "instance_id", "pop_size", "cx_prob", "mut_prob"]
        )
        .agg(
            objective_pct=("objective_pct", "mean")
        )
        .reset_index()
    )

    instances = sorted(summary["instance"].unique())
    cx_rates = sorted(summary["cx_prob"].unique())
    mut_order = sorted(summary["mut_prob"].unique())
    pop_sizes = sorted(summary["pop_size"].unique())

    # escala común para comparar instancias
    vmin = summary["objective_pct"].min()
    vmax = 100

    fig, axes = plt.subplots(
        2,
        len(instances),
        figsize=(3.0 * len(instances), 4.5),
        # sharey=True,
        squeeze=False
    )

    # dejar espacio a la derecha para la barra de color
    fig.subplots_adjust(right=1.2)

    for col, instance in enumerate(instances):

        # Obtener el id limpio de la instancia (ej. "0003")
        inst_id = summary[summary["instance"] == instance]["instance_id"].iloc[0]
        
        # Recuperar el best_group para esta instancia (tuplas de formato (cx, mut, pop))
        best_group = best_exps.get(inst_id, [])

        for row, cx in enumerate(cx_rates):
            ax = axes[row, col]

            inst_df = summary[
                (summary["instance"] == instance)
                & (summary["cx_prob"] == cx)
            ].copy()

            pivot = (
                inst_df
                .pivot_table(
                    index="pop_size",
                    columns="mut_prob",
                    values="objective_pct"
                )
                .reindex(columns=mut_order)
            )

            sns.heatmap(
                pivot,
                ax=ax,
                cmap="cividis",
                annot=True,
                fmt=".1f",
                linewidths=0.25,
                vmin=vmin,
                vmax=vmax,
                cbar=False,
                annot_kws={"size": 15}
            )

            # --- RESALTAR CONFIGURACIONES EN EL BEST_GROUP ---
            # Seaborn almacena los valores anotados en ax.texts ordenados por celdas (fila x columna)
            # El índice de la fila en el pivot corresponde a 'pop_size' y la columna a 'mut_prob'
            for t in ax.texts:
                
                text_val = t.get_text()
                if text_val == "" or text_val == "nan":
                    continue
                
                # Obtener la posición en la matriz del heatmap
                # t.get_position() devuelve (x, y) en coordenadas de datos del eje
                x_pos, y_pos = t.get_position()
                mut_idx = int(x_pos)
                pop_idx = int(y_pos)
                
                # Mapear índices de la matriz a valores reales de los parámetros
                if mut_idx < len(pivot.columns) and pop_idx < len(pivot.index):
                    mut_val = pivot.columns[mut_idx]
                    pop_val = pivot.index[pop_idx]
                    
                    # La tupla de configuración es (cx_rate, mut_prob, pop_size)
                    current_config = (cx, mut_val, pop_val)
                    
                    if current_config in best_group:
                        t.set_color("red")
                        # Opcional: poner el texto en negrita para que resalte más
                        t.set_weight("bold")

            if row == 0:
                ax.set_title(f"Instance {instance}", fontsize=15)

            if col == 0:
                ax.set_ylabel(f"cx = {cx}\npop size", fontsize=15)
            else:
                ax.set_ylabel("")

            # if row == 1:
            ax.set_xticklabels(
                    [f"{m:g}" for m in mut_order],
                    rotation=0,
                    fontsize=13
                )
            ax.set_yticklabels(
                    [f"{m:g}" for m in pop_sizes],
                    rotation=0,
                    fontsize=13
                )
            
            if row == 1:
                ax.set_xlabel(r"mut", fontsize=13)
            else:
                ax.set_xlabel("")
            #     ax.set_xticklabels([])

    # colorbar compartido
    cbar = fig.colorbar(
        axes[0, 0].collections[0],
        ax=axes,
        shrink=0.9
    )

    cbar.set_label(
        r"Objective Value (\%)",
        fontsize=15
    )
    cbar.ax.yaxis.set_label_position('left')
    cbar.ax.tick_params(labelsize=13)

    os.makedirs("figures", exist_ok=True)

    plt.savefig(
        "figures/parameter_tuning_heatmap.pgf",
        bbox_inches="tight"
    )

    plt.show()



def compute_best_group(configs, data, key="final_objective_value", correction="holm-bonferroni"):

    df = pd.DataFrame(data)

    # Calcular promedios y ordenar de mayor a menor rendimiento
    config_means = {}
    for c in configs:
        df_c = df[df["config"] == c]
        config_means[c] = np.mean(df_c[key].values) if not df_c.empty else -np.inf

    sorted_configs = sorted(configs, key=lambda x: config_means[x], reverse=True)

    # La mejor configuración es la primera del ordenamiento
    best_config = sorted_configs[0]
    df_best = df[df["config"] == best_config]
    obj_best = df_best[key].values

    # Calcular Wilcoxon contra todas las demás configuraciones
    comparisons = []
    for c in sorted_configs[1:]:
        df_c = df[df["config"] == c]
        obj_c = df_c[key].values
        
        if len(obj_best) == 0 or len(obj_c) == 0:
            continue
            
        _, p = wilcoxon(obj_best, obj_c)
        comparisons.append((p, c))

    if correction is None:
        return [best_config] + [c for p, c in comparisons if p >= 0.05]

    # 3. Aplicar Corrección de Holm-Bonferroni (Step-down)
    # Ordenar los p-valores de menor a mayor
    comparisons.sort(key=lambda x: x[0])
    
    m = len(comparisons)
    best_group = [best_config] # La mejor siempre pertenece al grupo
    stopped = False
    
    for i, (p, c) in enumerate(comparisons):
        # Umbral ajustado para la i-ésima prueba (índice base 0)
        threshold = 0.05 / (m - i)
        
        if not stopped:
            if p < threshold:
                # Hay diferencia significativa (se rechaza H0, no entra al grupo)
                pass
            else:
                # Primer p-valor que NO es significativo: detenemos el rechazo
                stopped = True
                best_group.append(c)
        else:
            # Todos los posteriores al punto de corte entran al grupo equivalente
            best_group.append(c)

    return best_group



def display_evaluation_final_results(experiments, shapiro_test=True, wilcoxon_test=True, obj_percentage=False):
    rows = []

    for exp in experiments:

        if obj_percentage:
            factor = 100.0 / exp.instance.best_result
        else:
            factor = 1.0

        greedy_result = exp.instance.greedy_result * factor
        obj = exp.objective_value * factor

        rows.append({
            "instance": f"{exp.instance.dataset}/{exp.instance.id}",
            "algorithm": exp.algorithm,
            "run": exp.run_id,
            "objective_value": obj,
            "greedy_result": greedy_result,
            "greedy_gap": (obj - greedy_result) / greedy_result * 100,
            "execution_time": exp.execution_time,
            "generations": exp.parameters["generations"]
        })

    df = pd.DataFrame(rows)

    # Agrupamiento base por instancia, algoritmo y generaciones
    summary = (
        df.groupby(["instance", "algorithm", "generations"])
        .agg(
            mean_objective=("objective_value", "mean"),
            std_objective=("objective_value", "std"),
            mean_greedy_gap=("greedy_gap", "mean"),
            std_greedy_gap=("greedy_gap", "std"),
            mean_time=("execution_time", "mean"),
            std_time=("execution_time", "std"),
            greedy_result=("greedy_result", "first")
        )
        .reset_index()
    )

    if shapiro_test:
        summary["obj_shapiro_p"] = None
        summary["time_shapiro_p"] = None

        for idx, row in summary.iterrows():
            inst = row["instance"]
            algo = row["algorithm"]
            gen = row["generations"]

            sub_df = df[(df["instance"] == inst) & (df["algorithm"] == algo) & (df["generations"] == gen)]
            obj_vals = sub_df["objective_value"].values
            time_vals = sub_df["execution_time"].values

            if len(obj_vals) >= 3:
                _, obj_p = shapiro(obj_vals)
                _, time_p = shapiro(time_vals)
            else:
                obj_p, time_p = None, None

            summary.at[idx, "obj_shapiro_p"] = obj_p
            summary.at[idx, "time_shapiro_p"] = time_p

    if wilcoxon_test:
        # Wilcoxon contra Greedy por cada combinación de instancia, algoritmo y generación
        summary["wilcoxon_vs_greedy"] = None

        for idx, row in summary.iterrows():
            inst = row["instance"]
            algo = row["algorithm"]
            gen = row["generations"]

            sub_df = df[(df["instance"] == inst) & (df["algorithm"] == algo) & (df["generations"] == gen)]
            obj_vals = sub_df["objective_value"].values
            greedy_vals = sub_df["greedy_result"].values

            if len(obj_vals) >= 3 and len(set(obj_vals - greedy_vals)) > 1:
                try:
                    _, w_p = wilcoxon(obj_vals, greedy_vals)
                except ValueError:
                    w_p = None
            else:
                w_p = None

            summary.at[idx, "wilcoxon_vs_greedy"] = w_p

    # Wilcoxon comparando algoritmos (ej. ssGA vs gGA) tanto para el objetivo como para el tiempo de ejecución
    if wilcoxon_test and df["algorithm"].nunique() > 1:
        comparisons = []
        for inst in df["instance"].unique():
            for gen in df["generations"].unique():
                sub_gen = df[(df["instance"] == inst) & (df["generations"] == gen)]
                algos = sub_gen["algorithm"].unique()
                
                if len(algos) >= 2:
                    algo1, algo2 = algos[0], algos[1]
                    
                    # Datos para objective_value ordenados por run
                    vals1_obj = sub_gen[sub_gen["algorithm"] == algo1].sort_values("run")["objective_value"].values
                    vals2_obj = sub_gen[sub_gen["algorithm"] == algo2].sort_values("run")["objective_value"].values

                    # Datos para execution_time ordenados por run
                    vals1_time = sub_gen[sub_gen["algorithm"] == algo1].sort_values("run")["execution_time"].values
                    vals2_time = sub_gen[sub_gen["algorithm"] == algo2].sort_values("run")["execution_time"].values

                    # Wilcoxon para objective_value
                    if len(vals1_obj) == len(vals2_obj) and len(vals1_obj) >= 3 and len(set(vals1_obj - vals2_obj)) > 1:
                        try:
                            _, comp_p_obj = wilcoxon(vals1_obj, vals2_obj)
                        except ValueError:
                            comp_p_obj = None
                    else:
                        comp_p_obj = None

                    # Wilcoxon para execution_time
                    if len(vals1_time) == len(vals2_time) and len(vals1_time) >= 3 and len(set(vals1_time - vals2_time)) > 1:
                        try:
                            _, comp_p_time = wilcoxon(vals1_time, vals2_time)
                        except ValueError:
                            comp_p_time = None
                    else:
                        comp_p_time = None

                    comparisons.append({
                        "instance": inst,
                        "generations": gen,
                        f"wilcoxon_{algo1}_vs_{algo2}_obj": comp_p_obj,
                        f"wilcoxon_{algo1}_vs_{algo2}_time": comp_p_time
                    })
        
        if comparisons:
            comp_df = pd.DataFrame(comparisons)
            summary = summary.merge(comp_df, on=["instance", "generations"], how="left")

    return summary
