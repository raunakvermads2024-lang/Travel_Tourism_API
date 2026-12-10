"""Small, additive SQLite migrations for installations without Alembic."""

from sqlalchemy import inspect, text

import models


def ensure_sqlite_schema(engine) -> None:
    """Add new nullable destination fields and maintain an SQLite R*Tree index."""
    inspector = inspect(engine)
    if "destinations" not in inspector.get_table_names():
        models.Base.metadata.create_all(bind=engine)

    existing = {column["name"] for column in inspect(engine).get_columns("destinations")}
    table_names = set(inspect(engine).get_table_names())
    user_columns = (
        {column["name"] for column in inspect(engine).get_columns("users")}
        if "users" in table_names else set()
    )
    with engine.begin() as connection:
        # Additive auth migration for databases created before password sign-in.
        if "users" in table_names and "password_hash" not in user_columns:
            connection.execute(text('ALTER TABLE users ADD COLUMN "password_hash" VARCHAR(255)'))

        for column in models.Destination.__table__.columns:
            if column.name in existing or column.primary_key:
                continue
            sql_type = column.type.compile(dialect=engine.dialect)
            connection.execute(
                text(f'ALTER TABLE destinations ADD COLUMN "{column.name}" {sql_type}')
            )

        connection.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_destinations_source_id "
            "ON destinations(source_id)"
        ))
        connection.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_destinations_lat_lon "
            "ON destinations(latitude, longitude)"
        ))
        connection.execute(text(
            "CREATE VIRTUAL TABLE IF NOT EXISTS destination_geo "
            "USING rtree(id, min_lat, max_lat, min_lon, max_lon)"
        ))
        connection.execute(text("""
            CREATE TRIGGER IF NOT EXISTS destinations_geo_insert
            AFTER INSERT ON destinations
            WHEN NEW.latitude IS NOT NULL AND NEW.longitude IS NOT NULL
            BEGIN
                INSERT OR REPLACE INTO destination_geo
                    (id, min_lat, max_lat, min_lon, max_lon)
                VALUES (NEW.id, NEW.latitude, NEW.latitude, NEW.longitude, NEW.longitude);
            END
        """))
        connection.execute(text("""
            CREATE TRIGGER IF NOT EXISTS destinations_geo_update
            AFTER UPDATE OF latitude, longitude ON destinations
            BEGIN
                DELETE FROM destination_geo WHERE id = OLD.id;
                INSERT OR REPLACE INTO destination_geo
                    (id, min_lat, max_lat, min_lon, max_lon)
                SELECT NEW.id, NEW.latitude, NEW.latitude, NEW.longitude, NEW.longitude
                WHERE NEW.latitude IS NOT NULL AND NEW.longitude IS NOT NULL;
            END
        """))
        connection.execute(text("""
            CREATE TRIGGER IF NOT EXISTS destinations_geo_delete
            AFTER DELETE ON destinations
            BEGIN
                DELETE FROM destination_geo WHERE id = OLD.id;
            END
        """))
        connection.execute(text("""
            INSERT OR REPLACE INTO destination_geo (id, min_lat, max_lat, min_lon, max_lon)
            SELECT id, latitude, latitude, longitude, longitude
            FROM destinations
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """))
