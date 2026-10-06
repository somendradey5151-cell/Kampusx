import sqlite3
from datetime import datetime, date, time
from getpass import getpass
from pathlib import Path
from urllib.parse import quote_plus

from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    Integer,
    Text,
    Float,
    Boolean,
    DateTime,
    Date,
    Time,
    ForeignKey,
    PrimaryKeyConstraint,
    text,
)
from sqlalchemy.sql.sqltypes import Numeric

from extensions import db
from models import (
    User,
    PasswordResetToken,
    LostFoundItem,
    Society,
    SocietyApplication,
    SocietyMember,
    MarketplaceItem,
    Event,
    EventProgram,
    EventRegistration,
    Notification,
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

SQLITE_DATABASE = BASE_DIR / "instance" / "campus.db"

POSTGRES_USER = "postgres"
POSTGRES_HOST = "localhost"
POSTGRES_PORT = "5432"
POSTGRES_DATABASE = "kampusx"


# Tables represented by the current models.py
MODEL_TABLES = [
    "user",
    "password_reset_token",
    "society",
    "event",
    "lost_found_item",
    "marketplace_item",
    "notification",
    "society_application",
    "society_member",
    "event_program",
    "event_registration",
]

# Legacy SQLite table which is not represented in models.py
LEGACY_TABLES = [
    "society_domain",
]


# ============================================================
# POSTGRESQL CONNECTION
# ============================================================

def get_postgres_engine():
    print()
    print("Enter your PostgreSQL password.")
    print("(The password will NOT be saved in this Python file.)")
    print()

    password = getpass("PostgreSQL password: ")

    if not password:
        raise RuntimeError(
            "PostgreSQL password cannot be empty."
        )

    encoded_password = quote_plus(password)

    postgres_url = (
        f"postgresql+psycopg://"
        f"{POSTGRES_USER}:"
        f"{encoded_password}@"
        f"{POSTGRES_HOST}:"
        f"{POSTGRES_PORT}/"
        f"{POSTGRES_DATABASE}"
    )

    return create_engine(
        postgres_url,
        future=True,
    )


# ============================================================
# SQLITE HELPERS
# ============================================================

def open_sqlite():
    if not SQLITE_DATABASE.exists():
        raise FileNotFoundError(
            f"SQLite database was not found:\n{SQLITE_DATABASE}"
        )

    connection = sqlite3.connect(
        str(SQLITE_DATABASE)
    )

    connection.row_factory = sqlite3.Row

    return connection


def get_sqlite_tables(connection):
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()

    return [
        row["name"]
        for row in rows
    ]


# ============================================================
# DATA CONVERSION
# ============================================================

def convert_value(value, target_type):

    if value is None:
        return None

    # --------------------------------------------------------
    # BOOLEAN
    # --------------------------------------------------------

    if isinstance(target_type, Boolean):

        if isinstance(value, bool):
            return value

        if isinstance(value, str):

            cleaned = value.strip().lower()

            if cleaned in {
                "1",
                "true",
                "t",
                "yes",
                "y",
            }:
                return True

            if cleaned in {
                "0",
                "false",
                "f",
                "no",
                "n",
            }:
                return False

        return bool(value)

    # --------------------------------------------------------
    # DATETIME
    # --------------------------------------------------------

    if isinstance(target_type, DateTime):

        if isinstance(value, datetime):
            return value

        if isinstance(value, date):
            return datetime.combine(
                value,
                time.min,
            )

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            formats = [
                "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S",
            ]

            for fmt in formats:

                try:
                    return datetime.strptime(
                        value,
                        fmt,
                    )
                except ValueError:
                    pass

            try:
                return datetime.fromisoformat(
                    value
                )
            except ValueError:
                pass

        return value

    # --------------------------------------------------------
    # DATE
    # --------------------------------------------------------

    if isinstance(target_type, Date):

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            try:
                return date.fromisoformat(
                    value
                )
            except ValueError:
                pass

        return value

    # --------------------------------------------------------
    # TIME
    # --------------------------------------------------------

    if isinstance(target_type, Time):

        if isinstance(value, time):
            return value

        if isinstance(value, datetime):
            return value.time()

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            formats = [
                "%H:%M:%S.%f",
                "%H:%M:%S",
                "%H:%M",
            ]

            for fmt in formats:

                try:
                    return datetime.strptime(
                        value,
                        fmt,
                    ).time()
                except ValueError:
                    pass

        return value

    # --------------------------------------------------------
    # FLOAT / NUMERIC
    # --------------------------------------------------------

    if isinstance(
        target_type,
        (Float, Numeric),
    ):

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            try:
                return float(value)
            except ValueError:
                pass

    # --------------------------------------------------------
    # INTEGER
    # --------------------------------------------------------

    if isinstance(
        target_type,
        Integer,
    ):

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            try:
                return int(value)
            except ValueError:
                pass

    return value


# ============================================================
# LEGACY TABLE TYPE CONVERSION
# ============================================================

def sqlite_type_to_sqlalchemy(type_name):

    declared = (
        type_name or ""
    ).upper()

    if "INT" in declared:
        return Integer()

    if any(
        word in declared
        for word in [
            "REAL",
            "FLOA",
            "DOUB",
        ]
    ):
        return Float()

    if "BOOL" in declared:
        return Boolean()

    if "DATE" in declared:

        if "TIME" in declared:
            return DateTime()

        return Date()

    if "TIME" in declared:
        return Time()

    if any(
        word in declared
        for word in [
            "CHAR",
            "CLOB",
            "TEXT",
        ]
    ):
        return Text()

    if any(
        word in declared
        for word in [
            "DECIMAL",
            "NUMERIC",
        ]
    ):
        return Numeric()

    return Text()


# ============================================================
# CREATE LEGACY TABLES
# ============================================================

def create_legacy_tables(
    sqlite_connection,
    postgres_connection,
    sqlite_tables,
):
    """
    Create legacy SQLite tables that are not represented
    in the current models.py.

    We intentionally do NOT recreate old SQLite foreign-key
    constraints here because these tables are legacy tables.
    Their actual data is preserved, while the current
    SQLAlchemy model schema remains the source of truth.
    """

    for table_name in LEGACY_TABLES:

        if table_name not in sqlite_tables:
            print(
                f"Legacy table not found: {table_name}"
            )
            continue

        print(
            f"Creating legacy table: {table_name}"
        )

        columns = sqlite_connection.execute(
            f'PRAGMA table_info("{table_name}")'
        ).fetchall()

        if not columns:
            continue

        column_definitions = []

        primary_key_columns = []

        for column in columns:

            column_name = column["name"]
            column_type = sqlite_type_to_sqlalchemy(
                column["type"]
            )

            column_definitions.append(
                Column(
                    column_name,
                    column_type,
                    nullable=not bool(
                        column["notnull"]
                    ),
                )
            )

            if column["pk"]:
                primary_key_columns.append(
                    (
                        column["pk"],
                        column_name,
                    )
                )

        if primary_key_columns:

            primary_key_columns.sort()

            primary_key_names = [
                name
                for _, name in primary_key_columns
            ]

            column_definitions.append(
                PrimaryKeyConstraint(
                    *primary_key_names
                )
            )

        metadata = MetaData()

        Table(
            table_name,
            metadata,
            *column_definitions,
        )

        metadata.create_all(
            postgres_connection,
            checkfirst=True,
        )

# ============================================================
# MIGRATE ONE TABLE
# ============================================================

def migrate_table(
    sqlite_connection,
    postgres_connection,
    table_name,
    target_table,
):

    print(
        f"Migrating: {table_name}"
    )

    source_columns = [
        row["name"]
        for row in sqlite_connection.execute(
            f'PRAGMA table_info("{table_name}")'
        ).fetchall()
    ]

    target_columns = {
        column.name: column
        for column in target_table.columns
    }

    common_columns = [
        column
        for column in source_columns
        if column in target_columns
    ]

    if not common_columns:

        print(
            "  No matching columns found. Skipping."
        )

        return 0

    rows = sqlite_connection.execute(
        f'SELECT * FROM "{table_name}"'
    ).fetchall()

    if not rows:

        print("  0 rows")

        return 0

    migrated = 0

    for row in rows:

        data = {}

        for column_name in common_columns:

            value = row[column_name]

            target_column = target_columns[
                column_name
            ]

            data[column_name] = convert_value(
                value,
                target_column.type,
            )

        postgres_connection.execute(
            target_table.insert().values(
                **data
            )
        )

        migrated += 1

    print(
        f"  {migrated} rows"
    )

    return migrated


# ============================================================
# RESET POSTGRESQL ID SEQUENCES
# ============================================================

def reset_id_sequence(
    postgres_connection,
    table_name,
):

    if table_name not in MODEL_TABLES:
        return

    sequence = postgres_connection.execute(
        text(
            """
            SELECT pg_get_serial_sequence(
                :table_name,
                'id'
            )
            """
        ),
        {
            "table_name":
                f"public.{table_name}"
        },
    ).scalar()

    if not sequence:
        return

    max_id = postgres_connection.execute(
        text(
            f'SELECT MAX(id) FROM "{table_name}"'
        )
    ).scalar()

    if max_id is None:
        return

    postgres_connection.execute(
        text(
            """
            SELECT setval(
                :sequence_name,
                :max_id,
                true
            )
            """
        ),
        {
            "sequence_name": sequence,
            "max_id": int(max_id),
        },
    )


# ============================================================
# COUNT TABLE ROWS
# ============================================================

def get_postgres_count(
    connection,
    table_name,
):

    result = connection.execute(
        text(
            f'SELECT COUNT(*) FROM "{table_name}"'
        )
    )

    return result.scalar()


# ============================================================
# VERIFY MIGRATION
# ============================================================

def verify_counts(
    sqlite_connection,
    postgres_connection,
    sqlite_tables,
):

    print()
    print("=" * 60)
    print("VERIFYING MIGRATION")
    print("=" * 60)
    print()

    all_tables = MODEL_TABLES + [
        table
        for table in LEGACY_TABLES
        if table in sqlite_tables
    ]

    success = True

    for table_name in all_tables:

        sqlite_count = sqlite_connection.execute(
            f'SELECT COUNT(*) FROM "{table_name}"'
        ).fetchone()[0]

        postgres_count = get_postgres_count(
            postgres_connection,
            table_name,
        )

        if sqlite_count == postgres_count:
            status = "OK"
        else:
            status = "MISMATCH"
            success = False

        print(
            f"{table_name:25} "
            f"SQLite={sqlite_count:<6} "
            f"PostgreSQL={postgres_count:<6} "
            f"{status}"
        )

    print()

    if success:
        print(
            "ALL TABLE COUNTS MATCH."
        )
    else:
        print(
            "WARNING: One or more table counts do not match."
        )

    return success


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 60)
    print("KAMPUSX SQLITE -> POSTGRESQL MIGRATION")
    print("=" * 60)

    # --------------------------------------------------------
    # PostgreSQL connection
    # --------------------------------------------------------

    print()
    print("Connecting to PostgreSQL...")

    postgres_engine = get_postgres_engine()

    with postgres_engine.connect() as connection:
        connection.execute(
            text("SELECT 1")
        )

    print(
        "PostgreSQL connection successful."
    )

    # --------------------------------------------------------
    # SQLite connection
    # --------------------------------------------------------

    print()
    print("Opening SQLite database...")

    sqlite_connection = open_sqlite()

    sqlite_tables = get_sqlite_tables(
        sqlite_connection
    )

    print()
    print("SQLite tables found:")

    for table in sqlite_tables:
        print(
            f"  {table}"
        )

    # --------------------------------------------------------
    # Check required tables
    # --------------------------------------------------------

    print()
    print("Checking expected tables...")

    missing_tables = [
        table
        for table in MODEL_TABLES
        if table not in sqlite_tables
    ]

    if missing_tables:

        print()
        print(
            "ERROR: Expected tables are missing:"
        )

        for table in missing_tables:
            print(
                f"  {table}"
            )

        sqlite_connection.close()
        postgres_engine.dispose()

        return

    print(
        "All expected model tables are present."
    )

    # --------------------------------------------------------
    # Create PostgreSQL model schema
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("CREATING POSTGRESQL SCHEMA")
    print("=" * 60)

    db.metadata.create_all(
        postgres_engine
    )

    print(
        "Model tables created successfully."
    )

    # --------------------------------------------------------
    # Create legacy tables
    # --------------------------------------------------------

    with postgres_engine.begin() as connection:

        create_legacy_tables(
            sqlite_connection,
            connection,
            sqlite_tables,
        )

    # --------------------------------------------------------
    # Migration order
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("MIGRATING DATA")
    print("=" * 60)

    migration_order = [
        "user",
        "society",
        "event",
        "lost_found_item",
        "marketplace_item",
        "notification",
        "password_reset_token",
        "society_application",
        "society_member",
        "event_program",
        "event_registration",
    ]

    # --------------------------------------------------------
    # Migrate model tables
    # --------------------------------------------------------

    with postgres_engine.begin() as connection:

        for table_name in migration_order:

            target_table = (
                db.metadata.tables.get(
                    table_name
                )
            )

            if target_table is None:

                print(
                    f"Target table not found: {table_name}"
                )

                continue

            migrate_table(
                sqlite_connection,
                connection,
                table_name,
                target_table,
            )

        # ----------------------------------------------------
        # Migrate legacy society_domain table
        # ----------------------------------------------------

        if "society_domain" in sqlite_tables:

            print(
                "Migrating: society_domain"
            )

            legacy_metadata = MetaData()

            legacy_table = Table(
                "society_domain",
                legacy_metadata,
                autoload_with=connection,
            )

            migrate_table(
                sqlite_connection,
                connection,
                "society_domain",
                legacy_table,
            )

        # ----------------------------------------------------
        # Reset sequences
        # ----------------------------------------------------

        print()
        print(
            "Resetting PostgreSQL ID sequences..."
        )

        for table_name in MODEL_TABLES:

            reset_id_sequence(
                connection,
                table_name,
            )

        print(
            "ID sequences updated."
        )

    # --------------------------------------------------------
    # Verify counts
    # --------------------------------------------------------

    with postgres_engine.connect() as connection:

        success = verify_counts(
            sqlite_connection,
            connection,
            sqlite_tables,
        )

    # --------------------------------------------------------
    # Close connections
    # --------------------------------------------------------

    sqlite_connection.close()

    postgres_engine.dispose()

    # --------------------------------------------------------
    # Final result
    # --------------------------------------------------------

    print()
    print("=" * 60)

    if success:

        print(
            "MIGRATION COMPLETED SUCCESSFULLY"
        )

        print("=" * 60)
        print()
        print(
            "SQLite database was NOT modified."
        )
        print(
            "Your SQLite backup remains safe."
        )
        print()

    else:

        print(
            "MIGRATION FINISHED WITH COUNT MISMATCHES"
        )

        print("=" * 60)
        print()
        print(
            "Do NOT switch KampusX to PostgreSQL yet."
        )
        print()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()