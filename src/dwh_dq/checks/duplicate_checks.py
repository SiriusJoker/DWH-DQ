
import logging

from sqlalchemy import text

logger = logging.getLogger(__name__)


def run_duplicate_checks(engine, metadata, config):
    duplicate_config = config.get("global_rules", {}).get(
        "duplicate_checks", {}
    )

    if not duplicate_config.get("enabled", False):
        logger.info("Duplicate checks are disabled.")
        return

    custom_keys = duplicate_config.get("custom", {})

    for schema, tables in metadata.items():
        for table, table_info in tables.items():
            full_table_name = f"{schema}.{table}"

            # Get PK columns from metadata
            primary_key = table_info.get("primary_key", [])

            # Use custom columns if configured
            if full_table_name in custom_keys:
                primary_key = custom_keys[full_table_name]

            if not primary_key:
                logger.warning(
                    "SKIP: No primary key defined for %s",
                    full_table_name,
                )
                continue

            columns = ", ".join(
                f'"{column}"' for column in primary_key
            )

            query = text(f"""
                SELECT COUNT(*)
                FROM (
                    SELECT {columns}
                    FROM "{schema}"."{table}"
                    GROUP BY {columns}
                    HAVING COUNT(*) > 1
                ) duplicates
            """)

            with engine.connect() as connection:
                duplicate_count = connection.execute(query).scalar_one()

            if duplicate_count == 0:
                logger.info(
                    "PASS: No duplicate primary keys in %s",
                    full_table_name,
                )
            else:
                logger.warning(
                    "FAIL: Found %s duplicate primary key combinations in %s",
                    duplicate_count,
                    full_table_name,
                )
