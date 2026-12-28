
import json
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = PROJECT_ROOT / "config"


def load_json(filename):
    file_path = CONFIG_DIR / filename

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_config():
    config_path = CONFIG_DIR / "dq_config.yaml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_metadata():
    return load_json("metadata.json")


def load_req_metadata():
    return load_json("required_datatypes.json")
