import yaml
import json
import logging


from sqlalchemy import text
from dwh_dq.database import engine

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler("logs/data_quality.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def load_config(path="dq_config.yaml"):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_null_checks(connection, config, metadata_path="metadata.json"):
    rules = config["global_rules"]["null_checks"]

    if not rules["enabled"]:
        return

    excluded = set(rules.get("exclude", []))


    with open(metadata_path, encoding="utf-8") as f:
        metadata = json.load(f)

    for schema, tables in metadata.items():
        for table, columns in tables.items():
            for column_info in columns:
                column = column_info["column"]
                full_name = f"{schema}.{table}.{column}"

                if full_name in excluded:
                    continue

                query = text(f'''
                    SELECT COUNT(*)
                    FROM "{schema}"."{table}"
                    WHERE "{column}" IS NULL
                ''')

                null_count = connection.execute(query).scalar()

                if null_count == 0:
                    logger.info("PASS: %s | NULLs: 0", full_name)
                else:
                    logger.warning(
                        "FAIL: %s | NULLs: %s",
                        full_name,
                        null_count
                    )


config = load_config()
with engine.connect() as connection:
    run_null_checks(connection, config)

