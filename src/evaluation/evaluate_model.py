
import torch
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)


# Binary task: 0 = Not fall, 1 = Fall (positive class)
CLASS_NAMES = ["Not fall", "Fall"]
CLASS_LABELS = [0, 1]
FALL_LABEL = 1


def evaluate_model(
    model,
    test_loader,
    device,
    checkpoint_path,
    output_dir
):
    """
    Evaluate a trained model on the test dataset.

    Args:
        model: Instantiated model architecture.
        test_loader: DataLoader containing test data.
        device: CPU or CUDA device.
        checkpoint_path: Path to the best model checkpoint.
        output_dir: Directory to save evaluation results.

    Returns:
        Dictionary containing evaluation metrics.
    """

    # --------------------------------------------------
    # 1. Setup
    # --------------------------------------------------

    device = torch.device(device)

    model = model.to(device)

    checkpoint_path = Path(checkpoint_path)
    output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    if not checkpoint_path.exists():
        raise FileNotFoundError(
            f"Checkpoint not found: {checkpoint_path}"
        )

    # --------------------------------------------------
    # 2. Load best model checkpoint
    # --------------------------------------------------

    state_dict = torch.load(
        checkpoint_path,
        map_location=device,
        weights_only=True
    )

    model.load_state_dict(state_dict)

    print("Best model checkpoint loaded successfully.")

    # --------------------------------------------------
    # 3. Run predictions
    # --------------------------------------------------

    model.eval()

    all_predictions = []
    all_targets = []

    with torch.no_grad():

        for X, y in test_loader:

            X = X.to(device)

            outputs = model(X)

            predictions = torch.argmax(outputs, dim=1)

            all_predictions.extend(
                predictions.cpu().numpy()
            )

            all_targets.extend(
                y.numpy()
            )

    if len(all_targets) == 0:
        raise ValueError("Test DataLoader is empty.")

    all_predictions = np.array(all_predictions)
    all_targets = np.array(all_targets)

    # --------------------------------------------------
    # 4. Calculate overall metrics
    # --------------------------------------------------

    accuracy = accuracy_score(
        all_targets,
        all_predictions
    )

    precision = precision_score(
        all_targets,
        all_predictions,
        labels=CLASS_LABELS,
        average="macro",
        zero_division=0
    )

    recall = recall_score(
        all_targets,
        all_predictions,
        labels=CLASS_LABELS,
        average="macro",
        zero_division=0
    )

    macro_f1 = f1_score(
        all_targets,
        all_predictions,
        labels=CLASS_LABELS,
        average="macro",
        zero_division=0
    )

    # --------------------------------------------------
    # 5. Calculate per-class metrics
    # --------------------------------------------------

    report = classification_report(
        all_targets,
        all_predictions,
        labels=CLASS_LABELS,
        target_names=CLASS_NAMES,
        output_dict=True,
        zero_division=0
    )

    report_df = pd.DataFrame(report).transpose()

    report_df.to_csv(
        output_dir / "classification_report.csv"
    )

    # --------------------------------------------------
    # 6. Fall detection recall
    # --------------------------------------------------

    fall_recall = recall_score(
        all_targets,
        all_predictions,
        labels=[FALL_LABEL],
        average="macro",
        zero_division=0
    )

    fall_precision = precision_score(
        all_targets,
        all_predictions,
        labels=[FALL_LABEL],
        average="macro",
        zero_division=0
    )

    fall_f1 = f1_score(
        all_targets,
        all_predictions,
        labels=[FALL_LABEL],
        average="macro",
        zero_division=0
    )

    # --------------------------------------------------
    # 7. Confusion matrix
    # --------------------------------------------------

    cm = confusion_matrix(
        all_targets,
        all_predictions,
        labels=CLASS_LABELS
    )

    # False alarm rate: share of real not-fall windows predicted as Fall
    tn, fp = int(cm[0, 0]), int(cm[0, 1])
    false_alarm_rate = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    fig, ax = plt.subplots(figsize=(8, 6))

    display = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=CLASS_NAMES
    )

    display.plot(
        cmap="Blues",
        values_format="d",
        ax=ax
    )

    ax.set_title("FanSense - Confusion Matrix")

    plt.tight_layout()

    plt.savefig(
        output_dir / "confusion_matrix.png",
        dpi=300
    )

    plt.close()

    # --------------------------------------------------
    # 8. Save predictions
    # --------------------------------------------------

    predictions_df = pd.DataFrame({
        "actual": all_targets,
        "predicted": all_predictions
    })

    predictions_df.to_csv(
        output_dir / "predictions.csv",
        index=False
    )

    # --------------------------------------------------
    # 9. Save overall metrics
    # --------------------------------------------------

    metrics = {
        "accuracy": float(accuracy),
        "precision_macro": float(precision),
        "recall_macro": float(recall),
        "macro_f1": float(macro_f1),
        "fall_recall": float(fall_recall),
        "fall_precision": float(fall_precision),
        "fall_f1": float(fall_f1),
        "false_alarm_rate": float(false_alarm_rate)
    }

    pd.DataFrame([metrics]).to_csv(
        output_dir / "metrics.csv",
        index=False
    )

    # --------------------------------------------------
    # 10. Print results
    # --------------------------------------------------

    print("\n========== MODEL EVALUATION ==========")

    print(f"Accuracy:       {accuracy:.4f}")
    print(f"Macro Precision:{precision:.4f}")
    print(f"Macro Recall:   {recall:.4f}")
    print(f"Macro F1:       {macro_f1:.4f}")
    print(f"Fall Recall:    {fall_recall:.4f}")
    print(f"Fall Precision: {fall_precision:.4f}")
    print(f"Fall F1:        {fall_f1:.4f}")
    print(f"False Alarm Rate (not-fall windows flagged as Fall): {false_alarm_rate:.4f}")

    print("\nClassification Report:")
    print(
        classification_report(
            all_targets,
            all_predictions,
            labels=CLASS_LABELS,
            target_names=CLASS_NAMES,
            zero_division=0
        )
    )

    print("\nEvaluation results saved to:", output_dir)

    print("======================================")

    return metrics
