
import logging

logger = logging.getLogger(__name__)


def run_datatype_checks(metadata, required_datatypes):
    for schema, tables in required_datatypes.items():
        for table, columns in tables.items():
            for required_column in columns:
                column_name = required_column["column"]

                actual_column = next(
                    (
                        col
                        for col in metadata.get(schema, {})
                        .get(table, [])
                        if col["column"] == column_name
                    ),
                    None
                )

                full_column_name = f"{schema}.{table}.{column_name}"

                if actual_column is None:
                    logger.warning(
                        "FAIL: Column %s does not exist in metadata",
                        full_column_name
                    )
                    continue

                parameters = ["type", "max_length", "precision", "scale"]
                mismatches = []

                for parameter in parameters:
                    expected = required_column.get(parameter)
                    actual = actual_column.get(parameter)

                    if expected != actual:
                        mismatches.append(
                            f"{parameter}: expected {expected}, actual {actual}"
                        )

                if mismatches:
                    logger.warning(
                        "FAIL: %s - %s",
                        full_column_name,
                        "; ".join(mismatches)
                    )
                else:
                    logger.info("PASS: %s", full_column_name)
