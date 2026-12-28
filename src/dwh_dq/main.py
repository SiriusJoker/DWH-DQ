
import logging
from pathlib import Path

from dwh_dq.database import engine
from dwh_dq.checks.null_checks import run_null_checks
from dwh_dq.checks.datatype_checks import run_datatype_checks
from dwh_dq.checks.default_record_checks import run_default_record_checks
from dwh_dq.checks.duplicate_checks import run_duplicate_checks
from dwh_dq.checks.update_insert_dt_checks import run_update_insert_dt_checks
from dwh_dq.checks.source_triplet_checks import run_source_triplet_checks
from dwh_dq.checks.scd_checks import run_scd_checks
from dwh_dq.metadata.config import (
    load_config,
    load_metadata,
    load_req_metadata,
)


def setup_logging():
    project_root = Path(__file__).resolve().parents[2]
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=log_dir / "data_quality.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


def main():
    setup_logging()

    config = load_config()
    metadata = load_metadata()
    required_datatypes = load_req_metadata()

    # run_null_checks(engine, metadata, config)
    # run_datatype_checks(metadata, required_datatypes)
    # run_default_record_checks(engine, metadata, config)
    # run_duplicate_checks(engine, metadata, config)
    # run_update_insert_dt_checks(engine, metadata, config)
    # run_source_triplet_checks(engine, metadata, config)
    run_scd_checks(engine, metadata, config)

if __name__ == "__main__":
    main()
