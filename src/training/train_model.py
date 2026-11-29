import torch
import pandas as pd

from pathlib import Path
from sklearn.metrics import f1_score, precision_score, recall_score


CLASS_LABELS = [0, 1]   # 0 Not fall, 1 Fall (binary task)
FALL_LABEL = 1


def train_model(
    model,
    train_loader,
    val_loader,
    optimizer,
    device,
    checkpoint_path,
    history_path,
    epochs=50,
    patience=7,
    class_weights=None
):
    """
    Shared training loop for all FanSense models.

    Args:
        class_weights: optional tensor of shape (num_classes,) on `device`,
                       passed to CrossEntropyLoss to handle class imbalance.

    Returns:
        (model with best weights loaded, history list of dicts)
    """

    # Move model to GPU or CPU
    model = model.to(device)

    # Loss function (weighted if class_weights is given)
    if class_weights is not None:
        class_weights = class_weights.to(device)
    criterion = torch.nn.CrossEntropyLoss(weight=class_weights)

    # Early stopping variables
    best_val_loss = float("inf")
    epochs_without_improvement = 0

    # Store training history
    history = []

    # Prepare output paths
    checkpoint_path = Path(checkpoint_path)
    history_path = Path(history_path)

    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.parent.mkdir(parents=True, exist_ok=True)

    # ==============================
    # TRAINING LOOP
    # ==============================

    for epoch in range(epochs):

        model.train()

        total_train_loss = 0
        correct_train = 0
        total_train = 0

        for X, y in train_loader:

            X = X.to(device)
            y = y.to(device)

            optimizer.zero_grad()

            outputs = model(X)

            loss = criterion(outputs, y)

            loss.backward()

            optimizer.step()

            total_train_loss += loss.item() * X.size(0)

            predictions = torch.argmax(outputs, dim=1)

            correct_train += (predictions == y).sum().item()

            total_train += y.size(0)

        if total_train == 0:
            raise ValueError("Training loader is empty.")

        train_loss = total_train_loss / total_train
        train_accuracy = correct_train / total_train

        # ==============================
        # VALIDATION LOOP
        # ==============================

        model.eval()

        total_val_loss = 0
        correct_val = 0
        total_val = 0

        val_preds = []
        val_targets = []

        with torch.no_grad():

            for X, y in val_loader:

                X = X.to(device)
                y = y.to(device)

                outputs = model(X)

                loss = criterion(outputs, y)

                total_val_loss += loss.item() * X.size(0)

                predictions = torch.argmax(outputs, dim=1)

                correct_val += (predictions == y).sum().item()

                total_val += y.size(0)

                val_preds.extend(predictions.cpu().numpy())
                val_targets.extend(y.cpu().numpy())

        if total_val == 0:
            raise ValueError("Validation loader is empty.")

        val_loss = total_val_loss / total_val
        val_accuracy = correct_val / total_val

        val_macro_f1 = f1_score(
            val_targets,
            val_preds,
            labels=CLASS_LABELS,
            average="macro",
            zero_division=0
        )

        val_fall_recall = recall_score(
            val_targets,
            val_preds,
            labels=[FALL_LABEL],
            average="macro",
            zero_division=0
        )

        val_fall_precision = precision_score(
            val_targets,
            val_preds,
            labels=[FALL_LABEL],
            average="macro",
            zero_division=0
        )

        # ==============================
        # RECORD TRAINING HISTORY
        # ==============================

        history.append({
            "epoch": epoch + 1,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val_loss": val_loss,
            "val_accuracy": val_accuracy,
            "val_macro_f1": val_macro_f1,
            "val_fall_recall": val_fall_recall,
            "val_fall_precision": val_fall_precision
        })

        print(
            f"Epoch [{epoch + 1}/{epochs}] "
            f"Train Loss: {train_loss:.4f} "
            f"Train Acc: {train_accuracy:.4f} "
            f"Val Loss: {val_loss:.4f} "
            f"Val Acc: {val_accuracy:.4f} "
            f"Val F1: {val_macro_f1:.4f} "
            f"Fall Rec: {val_fall_recall:.4f} "
            f"Fall Prec: {val_fall_precision:.4f}"
        )

        # Save history after every epoch
        pd.DataFrame(history).to_csv(history_path, index=False)

        # ==============================
        # SAVE BEST MODEL (by val loss)
        # ==============================

        if val_loss < best_val_loss:

            best_val_loss = val_loss

            epochs_without_improvement = 0

            torch.save(model.state_dict(), checkpoint_path)

            print("Best model checkpoint saved!")

        else:

            epochs_without_improvement += 1

        # ==============================
        # EARLY STOPPING
        # ==============================

        if epochs_without_improvement >= patience:

            print(f"\nEarly stopping triggered at epoch {epoch + 1}")

            break

    # ==============================
    # RESTORE BEST MODEL
    # ==============================

    model.load_state_dict(
        torch.load(
            checkpoint_path,
            map_location=device,
            weights_only=True
        )
    )

    print("\nTraining complete!")
    print(f"Best validation loss: {best_val_loss:.4f}")
    print(f"Checkpoint saved at: {checkpoint_path}")
    print(f"Training history saved at: {history_path}")

    return model, history