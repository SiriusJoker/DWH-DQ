
import logging

from sqlalchemy import text

logger = logging.getLogger(__name__)


def run_source_triplet_checks(engine, metadata, config):
    check_config = config.get("global_rules", {}).get(
        "source_triplet", {}
    )

    if not check_config.get("enabled", False):
        logger.info("Source triplet checks are disabled.")
        return

    configured_columns = check_config.get("columns", [])
    fixed_columns = [
        column for column in configured_columns
        if "*" not in column
    ]

    pattern_columns = [
        column for column in configured_columns
        if "*" in column
    ]

    excluded = set(check_config.get("exclude", []))

    for schema, tables in metadata.items():
        if schema in excluded:
            logger.info(
                "Skipping source triplet checks for schema %s",
                schema,
            )
            continue

        for table, table_info in tables.items():
            column_names = {
                column["column"]
                for column in table_info["columns"]
            }

            source_id_columns = [
                column
                for column in column_names
                if any(
                    column.endswith(pattern.replace("*", ""))
                    for pattern in pattern_columns
                )
            ]

            if not all(
                column in column_names for column in fixed_columns
            ) or not source_id_columns:
                logger.info(
                    "SKIP: Source triplet columns not found in %s.%s",
                    schema,
                    table,
                )
                continue

            for source_id_column in source_id_columns:
                triplet_columns = fixed_columns + [source_id_column]

                columns_sql = ", ".join(
                    f'"{column}"' for column in triplet_columns
                )

                query = text(f"""
                    SELECT COUNT(*)
                    FROM (
                        SELECT {columns_sql}
                        FROM "{schema}"."{table}"
                        GROUP BY {columns_sql}
                        HAVING COUNT(*) > 1
                    ) duplicates
                """)

                with engine.connect() as connection:
                    duplicate_count = connection.execute(
                        query
                    ).scalar_one()

                full_table_name = f"{schema}.{table}"

                if duplicate_count == 0:
                    logger.info(
                        "PASS: Source triplet is unique in %s (%s)",
                        full_table_name,
                        source_id_column,
                    )
                else:
                    logger.warning(
                        "FAIL: Found %s duplicate source triplets in %s (%s)",
                        duplicate_count,
                        full_table_name,
                        source_id_column,
                    )
