"""Add columns that exist in the models but not yet in the database. Safe to run twice.
Back up the database first. Usage: python sync_db.py"""
from sqlalchemy import inspect, text
from app import create_app
from app.models import db

with create_app().app_context():
    db.create_all()
    insp, quote = inspect(db.engine), db.engine.dialect.identifier_preparer.quote
    with db.engine.begin() as con:
        for table in db.metadata.sorted_tables:
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in have:
                    kind = col.type.compile(db.engine.dialect)
                    con.execute(text(f"ALTER TABLE {quote(table.name)} ADD COLUMN {quote(col.name)} {kind}"))
                    print("added", f"{table.name}.{col.name}")
    print("done")
