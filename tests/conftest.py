import os
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database import Base, get_db
from app.main import app

# Production configuration stays PostgreSQL. SQLite is a limited local smoke-test fallback.
smoke = os.environ.get("VAULT_SQLITE_SMOKE") == "1"
if smoke:
    from sqlalchemy.pool import StaticPool
    test_engine = create_engine("sqlite://", poolclass=StaticPool,
                                connect_args={"check_same_thread": False})
    @event.listens_for(test_engine, "connect")
    def configure_sqlite(connection, _):
        connection.isolation_level = None
        connection.execute("PRAGMA foreign_keys=ON")
    @event.listens_for(test_engine, "begin")
    def explicit_begin(connection):
        connection.exec_driver_sql("BEGIN")
else:
    test_url = make_url(settings.database_url).set(database="vault_test_db")
    if test_url.get_backend_name() != "postgresql" or test_url.database != "vault_test_db":
        raise RuntimeError("Tests require the dedicated PostgreSQL vault_test_db")
    test_engine = create_engine(test_url)

@pytest.fixture(autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    connection = test_engine.connect()
    transaction = connection.begin()
    def override_get_db():
        with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    try:
        yield connection
    finally:
        app.dependency_overrides.pop(get_db, None)
        transaction.rollback()
        connection.close()
