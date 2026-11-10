
import torch
import pandas as pd

from pathlib import Path


def train_model(
    model,
    train_loader,
    val_loader,
    optimizer,
    device,
    checkpoint_path,
    history_path,
    epochs=50,
    patience=7
):

    # Move model to GPU or CPU
    model = model.to(device)

    # Loss function
    criterion = torch.nn.CrossEntropyLoss()

    # Early stopping variables
    best_val_loss = float("inf")
    epochs_without_improvement = 0

    # Store training history
    history = []

    # Prepare output paths
    checkpoint_path = Path(checkpoint_path)
    history_path = Path(history_path)

    checkpoint_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    history_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ==============================
    # TRAINING LOOP
    # ==============================

    for epoch in range(epochs):

        model.train()

        total_train_loss = 0
        correct_train = 0
        total_train = 0

        # Training batches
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

        # Check for empty training loader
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

        # Check for empty validation loader
        if total_val == 0:
            raise ValueError("Validation loader is empty.")

        val_loss = total_val_loss / total_val
        val_accuracy = correct_val / total_val

        # ==============================
        # RECORD TRAINING HISTORY
        # ==============================

        history.append({
            "epoch": epoch + 1,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "val_loss": val_loss,
            "val_accuracy": val_accuracy
        })

        print(
            f"Epoch [{epoch + 1}/{epochs}] "
            f"Train Loss: {train_loss:.4f} "
            f"Train Acc: {train_accuracy:.4f} "
            f"Val Loss: {val_loss:.4f} "
            f"Val Acc: {val_accuracy:.4f}"
        )

        # Save history after every epoch
        pd.DataFrame(history).to_csv(
            history_path,
            index=False
        )

        # ==============================
        # SAVE BEST MODEL
        # ==============================

        if val_loss < best_val_loss:

            best_val_loss = val_loss

            epochs_without_improvement = 0

            torch.save(
                model.state_dict(),
                checkpoint_path
            )

            print("Best model checkpoint saved!")

        else:

            epochs_without_improvement += 1

        # ==============================
        # EARLY STOPPING
        # ==============================

        if epochs_without_improvement >= patience:

            print(
                f"\nEarly stopping triggered at epoch {epoch + 1}"
            )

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
