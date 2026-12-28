
import json
from sqlalchemy import text
from dwh_dq.database import engine

SCHEMAS = ['sa_grocery_instore_sales', 'sa_grocery_online_sales', 'bl_3nf', 'bl_dm']

query = text("""
    SELECT
        c.table_schema,
        c.table_name,
        c.column_name,
        c.data_type,
        c.character_maximum_length,
        c.numeric_precision,
        c.numeric_scale,
        c.ordinal_position,
        CASE
            WHEN pk.column_name IS NOT NULL THEN TRUE
            ELSE FALSE
        END AS is_primary_key
    FROM information_schema.columns c
    LEFT JOIN (
        SELECT
            kcu.table_schema,
            kcu.table_name,
            kcu.column_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
            AND tc.table_name = kcu.table_name
        WHERE tc.constraint_type = 'PRIMARY KEY'
    ) pk
        ON c.table_schema = pk.table_schema
        AND c.table_name = pk.table_name
        AND c.column_name = pk.column_name
    WHERE c.table_schema = ANY(:schemas)
    AND NOT EXISTS (
        SELECT 1
        FROM pg_inherits i
        WHERE i.inhrelid = (
            quote_ident(c.table_schema) || '.' ||
            quote_ident(c.table_name)
        )::regclass
    )
    ORDER BY c.table_schema, c.table_name, c.ordinal_position
""")

metadata = {}

with engine.connect() as conn:
    result = conn.execute(query, {"schemas": SCHEMAS})

    for row in result.mappings():
        schema = row["table_schema"]
        table = row["table_name"]

        metadata.setdefault(schema, {})
        metadata[schema].setdefault(
            table,
            {"columns": [], "primary_key": []}
        )

        column_info = {
            "column": row["column_name"],
            "type": row["data_type"]
        }

        if row["character_maximum_length"] is not None:
            column_info["max_length"] = row["character_maximum_length"]

        if row["numeric_precision"] is not None:
            column_info["precision"] = row["numeric_precision"]

        if row["numeric_scale"] is not None:
            column_info["scale"] = row["numeric_scale"]

        metadata[schema][table]["columns"].append(column_info)

        if row["is_primary_key"]:
            metadata[schema][table]["primary_key"].append(
                row["column_name"]
            )

with open("../../../config/metadata.json", "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4, ensure_ascii=False)

print("Metadata saved successfully!")
