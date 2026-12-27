import os
from pathlib import Path
from google.cloud import storage

BUCKET_NAME = os.environ["GCS_BUCKET_NAME"]
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", "/app/chroma_data"))
BACKUP_PREFIX = "chroma-backup/chroma_data/"

def restore_chroma():
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)

    client = storage.Client(
    project=os.getenv("GOOGLE_CLOUD_PROJECT", "mysmartaiworkspace")
)

    blobs = list(client.list_blobs(BUCKET_NAME, prefix=BACKUP_PREFIX))

    if not blobs:
        raise RuntimeError("No ChromaDB backup found in GCS.")

    for blob in blobs:
        relative_path = blob.name.removeprefix(BACKUP_PREFIX)

        if not relative_path or blob.name.endswith("/"):
            continue

        destination = CHROMA_PATH / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)

        blob.download_to_filename(str(destination))

    print("ChromaDB backup restored successfully.")

if __name__ == "__main__":
    restore_chroma()