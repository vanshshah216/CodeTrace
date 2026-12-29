from alembic import context
from sqlalchemy import create_engine

from codetrace_server.config import settings
from codetrace_server.db import Base

with create_engine(settings().database).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
