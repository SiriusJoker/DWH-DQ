
import logging

from sqlalchemy import text

logger = logging.getLogger(__name__)


def run_update_insert_dt_checks(engine, metadata, config):
    check_config = config.get("global_rules", {}).get(
        "update_insert_dt", {}
    )

    if not check_config.get("enabled", False):
        logger.info("Update/insert datetime checks are disabled.")
        return

    columns = check_config.get("columns", {})
    left_column = columns.get("left")
    right_column = columns.get("right")
    operator = columns.get("operator")

    allowed_operators = {
        ">=": ">=",
        "<=": "<=",
        "=": "=",
        ">": ">",
        "<": "<",
    }

    if operator not in allowed_operators:
        logger.error("Unsupported comparison operator: %s", operator)
        return

    operator = allowed_operators[operator]

    excluded = set(check_config.get("exclude", []))

    for schema, tables in metadata.items():

        for table, table_info in tables.items():
            full_table_name = f"{schema}.{table}"

            if schema in excluded or full_table_name in excluded:
                logger.info("Skipping update/insert datetime check for %s", full_table_name)
                continue

            column_names = {
                column["column"]
                for column in table_info["columns"]
            }

            if left_column not in column_names or right_column not in column_names:
                logger.warning(
                    "SKIP: Required datetime columns are missing in %s.%s",
                    schema,
                    table,
                )
                continue

            query = text(f"""
                SELECT COUNT(*)
                FROM "{schema}"."{table}"
                WHERE "{left_column}" {operator} "{right_column}"
                    IS NOT TRUE
            """)

            with engine.connect() as connection:
                invalid_count = connection.execute(query).scalar_one()

            full_table_name = f"{schema}.{table}"

            if invalid_count == 0:
                logger.info(
                    "PASS: Datetime comparison check passed for %s",
                    full_table_name,
                )
            else:
                logger.warning(
                    "FAIL: Found %s records violating datetime comparison in %s",
                    invalid_count,
                    full_table_name,
                )
