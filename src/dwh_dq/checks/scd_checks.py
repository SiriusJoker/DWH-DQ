
import logging

from sqlalchemy import text

logger = logging.getLogger(__name__)


def run_scd_checks(engine, metadata, config):
    global_rules = config.get("global_rules", {})

    for check_name, scd_config in global_rules.items():
        if not check_name.endswith("_scd"):
            continue

        if not scd_config.get("enabled", False):
            logger.info("SCD check %s is disabled.", check_name)
            continue

        table_name = scd_config.get("table")
        configured_columns = scd_config.get("columns", [])
        condition = scd_config.get("condition", {})

        if not table_name or "." not in table_name:
            logger.error(
                "Invalid table configuration for SCD check %s",
                check_name,
            )
            continue

        schema, table = table_name.split(".", 1)

        condition_column = condition.get("column")
        operator = condition.get("operator")
        condition_value = condition.get("value")

        allowed_operators = {"=", "!=", ">", "<", ">=", "<="}

        if operator not in allowed_operators:
            logger.error(
                "Unsupported operator in SCD check %s: %s",
                check_name,
                operator,
            )
            continue

        table_info = metadata.get(schema, {}).get(table)

        if table_info is None:
            logger.warning(
                "SKIP: Table %s not found in metadata",
                table_name,
            )
            continue

        column_names = {
            column["column"] for column in table_info["columns"]
        }

        # Resolve configured columns, including *_src_id
        check_columns = []

        for column in configured_columns:
            if column == "*_src_id":
                matching_columns = sorted(
                    name for name in column_names
                    if name.endswith("_src_id")
                )
                check_columns.extend(matching_columns)
            else:
                check_columns.append(column)

        check_columns = list(dict.fromkeys(check_columns))

        required_columns = set(check_columns) | {condition_column}

        if not check_columns or not required_columns.issubset(column_names):
            logger.warning(
                "SKIP: Required columns are missing in %s",
                table_name,
            )
            continue

        columns_sql = ", ".join(
            f'"{column}"' for column in check_columns
        )

        query = text(f"""
            SELECT COUNT(*)
            FROM (
                SELECT {columns_sql}
                FROM "{schema}"."{table}"
                WHERE "{condition_column}" {operator} :condition_value
                GROUP BY {columns_sql}
                HAVING COUNT(*) > 1
            ) duplicates
        """)

        with engine.connect() as connection:
            duplicate_count = connection.execute(
                query,
                {"condition_value": condition_value},
            ).scalar_one()

        if duplicate_count == 0:
            logger.info(
                "PASS: SCD check %s passed for %s",
                check_name,
                table_name,
            )
        else:
            logger.warning(
                "FAIL: SCD check %s found %s duplicate active records in %s",
                check_name,
                duplicate_count,
                table_name,
            )
