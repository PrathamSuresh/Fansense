
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path


MODEL_NAMES = ["CNN", "LSTM", "CNN_LSTM"]

METRICS = [
    "accuracy",
    "precision_macro",
    "recall_macro",
    "macro_f1",
    "fall_recall"
]


def benchmark_models(results_dir, output_dir=None):
    """
    Compare CNN, LSTM and CNN-LSTM using their saved evaluation metrics.

    Args:
        results_dir: Directory containing individual model result folders.
        output_dir: Directory where comparison results will be saved.

    Returns:
        DataFrame containing model comparison results.
    """

    results_dir = Path(results_dir)

    if output_dir is None:
        output_dir = results_dir / "Benchmark"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    model_results = []

    # --------------------------------------------------
    # 1. Load evaluation metrics
    # --------------------------------------------------

    for model_name in MODEL_NAMES:

        metrics_path = results_dir / model_name / "metrics.csv"

        if not metrics_path.exists():
            print(f"WARNING: Results not found for {model_name}.")
            continue

        metrics_df = pd.read_csv(metrics_path)

        if metrics_df.empty:
            print(f"WARNING: Empty metrics file for {model_name}.")
            continue

        missing_metrics = [
            metric for metric in METRICS
            if metric not in metrics_df.columns
        ]

        if missing_metrics:
            raise ValueError(
                f"{model_name} is missing metrics: {missing_metrics}"
            )

        result = metrics_df.iloc[0][METRICS].to_dict()
        result["model"] = model_name

        model_results.append(result)

    if not model_results:
        raise ValueError("No model evaluation results were found.")

    # --------------------------------------------------
    # 2. Create comparison table
    # --------------------------------------------------

    comparison_df = pd.DataFrame(model_results)

    comparison_df = comparison_df[
        ["model"] + METRICS
    ]

    # Rank models using macro F1
    comparison_df["rank"] = (
        comparison_df["macro_f1"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    comparison_df = comparison_df.sort_values(
        by="macro_f1",
        ascending=False
    ).reset_index(drop=True)

    # --------------------------------------------------
    # 3. Save comparison CSV
    # --------------------------------------------------

    comparison_df.to_csv(
        output_dir / "model_comparison.csv",
        index=False
    )

    # --------------------------------------------------
    # 4. Generate metric comparison charts
    # --------------------------------------------------

    chart_metrics = {
        "accuracy": "Accuracy Comparison",
        "macro_f1": "Macro F1 Comparison",
        "fall_recall": "Fall Recall Comparison"
    }

    for metric, title in chart_metrics.items():

        fig, ax = plt.subplots(figsize=(8, 5))

        ax.bar(
            comparison_df["model"],
            comparison_df[metric]
        )

        ax.set_title(title)
        ax.set_ylabel("Score")
        ax.set_ylim(0, 1)
        ax.set_xlabel("Model")

        ax.grid(axis="y", alpha=0.3)

        plt.tight_layout()

        plt.savefig(
            output_dir / f"{metric}_comparison.png",
            dpi=300
        )

        plt.close()

    # --------------------------------------------------
    # 5. Print final results
    # --------------------------------------------------

    print("\n========== FANSENSE MODEL BENCHMARK ==========")

    print(comparison_df.to_string(index=False))

    print("\nBest model based on Macro F1:")

    best_model = comparison_df.iloc[0]

    print(f"Model: {best_model['model']}")
    print(f"Macro F1: {best_model['macro_f1']:.4f}")

    print("\nBenchmark results saved to:", output_dir)

    print("==============================================")

    return comparison_df
