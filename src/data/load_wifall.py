from pathlib import Path
import pandas as pd


# Locate the WiFall dataset
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "data"
    / "external_datasets"
    / "WiFall"
)


def load_wifall(dataset_dir=DATASET_DIR):

    recordings = []

    # Find all participant folders
    participant_folders = sorted(
        folder for folder in dataset_dir.iterdir()
        if folder.is_dir() and folder.name.startswith("ID")
    )

    print(f"Found {len(participant_folders)} participants.")

    # Visit each participant
    for participant_folder in participant_folders:

        participant_id = participant_folder.name

        # Find activity folders
        activity_folders = sorted(
            folder for folder in participant_folder.iterdir()
            if folder.is_dir()
        )

        # Visit each activity
        for activity_folder in activity_folders:

            activity = activity_folder.name.lower()

            # Find CSV recordings
            csv_files = sorted(activity_folder.glob("*.csv"))

            # Load each recording
            for csv_file in csv_files:

                try:
                    df = pd.read_csv(csv_file)

                    recordings.append({
                        "participant_id": participant_id,
                        "activity": activity,
                        "recording_id": csv_file.stem,
                        "data": df
                    })

                except Exception as error:
                    print(f"Could not load {csv_file}: {error}")

    return recordings


if __name__ == "__main__":

    recordings = load_wifall()

    print("\nDataset loading complete!")
    print(f"Total recordings loaded: {len(recordings)}")

    if recordings:
        first = recordings[0]

        print("\nFirst recording:")
        print(f"Participant: {first['participant_id']}")
        print(f"Activity: {first['activity']}")
        print(f"Recording: {first['recording_id']}")
        print(f"Shape: {first['data'].shape}")

        print("\nColumn names:")
        print(first["data"].columns.tolist())