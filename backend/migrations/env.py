from alembic import context
from sqlalchemy import text
from backend.database import engine

with engine.begin() as connection:
    connection.execute(text("SELECT pg_advisory_xact_lock(54262477)"))
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
