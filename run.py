"""Minimal Adaption SDK starter for the Uncharted Data Challenge."""
import os
from pathlib import Path
from adaption import Adaption


def load_env(path: str = ".env") -> None:
    env = Path(path)
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def main() -> None:
    load_env()
    client = Adaption()  # reads ADAPTION_API_KEY

    # 1. Upload a local dataset
    # result = client.datasets.upload_file("elder_fraud.csv")
    # dataset_id = result.dataset_id

    # 2. Start an adaptation run (map your columns to prompt/completion)
    # run = client.datasets.run(
    #     dataset_id,
    #     column_mapping={"prompt": "instruction", "completion": "response"},
    # )

    # 3. Wait & download
    # status = client.datasets.wait_for_completion(dataset_id, timeout=600)
    # print(client.datasets.download(dataset_id))

    print("Adaption client ready.")


if __name__ == "__main__":
    main()
