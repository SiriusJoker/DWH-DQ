import logging

from sqlalchemy import text

logger = logging.getLogger(__name__)


def run_null_checks(engine, metadata, config):
    null_config = config.get("global_rules", {}).get("null_checks", {})

    if not null_config.get("enabled", False):
        logger.info("NULL checks are disabled.")
        return

    excluded_columns = set(null_config.get("exclude", []))

    for schema, tables in metadata.items():
        for table, columns in tables.items():
            for column_info in columns:
                column = column_info["column"]

                full_column_name = f"{schema}.{table}.{column}"

                if full_column_name in excluded_columns:
                    logger.info("Skipping NULL check: %s", full_column_name)
                    continue

                query = text(
                    f'''
                    SELECT COUNT(*)
                    FROM "{schema}"."{table}"
                    WHERE "{column}" IS NULL
                    '''
                )

                with engine.connect() as connection:
                    null_count = connection.execute(query).scalar_one()

                if null_count == 0:
                    logger.info("PASS: %s contains no NULL values", full_column_name)
                else:
                    logger.warning(
                        "FAIL: %s contains %s NULL values",
                        full_column_name,
                        null_count,
                    )