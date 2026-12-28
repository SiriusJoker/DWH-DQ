
import logging

from sqlalchemy import text

logger = logging.getLogger(__name__)


def run_default_record_checks(engine, metadata, config):
    default_config = config.get("global_rules", {}).get(
        "default_record", {}
    )

    if default_config.get("enabled", False):
        logger.info("Default record checks are disabled.")
        return

    default_value_id = -1
    default_value_date = "1900-01-01"

    excluded_tables = set(default_config.get("exclude", []))

    query = text("""
        SELECT
            kcu.table_schema,
            kcu.table_name,
            kcu.column_name,
            c.data_type,
            kcu.ordinal_position
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
            AND tc.table_name = kcu.table_name
        JOIN information_schema.columns c
            ON c.table_schema = kcu.table_schema
            AND c.table_name = kcu.table_name
            AND c.column_name = kcu.column_name
        WHERE tc.constraint_type = 'PRIMARY KEY'
        ORDER BY
            kcu.table_schema,
            kcu.table_name,
            kcu.ordinal_position
    """)

    with engine.connect() as connection:
        pk_columns = connection.execute(query).mappings().all()

        primary_keys = {}

        for row in pk_columns:
            schema = row["table_schema"]
            table = row["table_name"]
            column = row["column_name"]
            data_type = row["data_type"]

            table_name = f"{schema}.{table}"

            if table_name in excluded_tables:
                continue

            if table_name not in {
                f"{s}.{t}"
                for s, tables in metadata.items()
                for t in tables
            }:
                continue

            if column.endswith("_id"):
                value = default_value_id
            elif data_type in ("date", "timestamp without time zone",
                               "timestamp with time zone"):
                value = default_value_date
            else:
                logger.warning(
                    "Skipping unsupported PK column: %s.%s.%s",
                    schema,
                    table,
                    column,
                )
                continue

            primary_keys.setdefault(
                (schema, table), []
            ).append((column, value, data_type))

        for (schema, table), columns in primary_keys.items():
            conditions = []
            parameters = {}

            for index, (column, value, data_type) in enumerate(columns):
                parameter_name = f"value_{index}"

                if data_type in (
                    "date",
                    "timestamp without time zone",
                    "timestamp with time zone",
                ):
                    conditions.append(
                        f'"{column}" = CAST(:{parameter_name} AS {data_type})'
                    )
                else:
                    conditions.append(f'"{column}" = :{parameter_name}')

                parameters[parameter_name] = value

            where_clause = " AND ".join(conditions)

            check_query = text(f"""
                SELECT EXISTS (
                    SELECT 1
                    FROM "{schema}"."{table}"
                    WHERE {where_clause}
                )
            """)

            exists = connection.execute(
                check_query, parameters
            ).scalar_one()

            full_table_name = f"{schema}.{table}"

            if exists:
                logger.info(
                    "PASS: Default record exists in %s",
                    full_table_name,
                )
            else:
                logger.warning(
                    "FAIL: Default record does not exist in %s",
                    full_table_name,
                )
