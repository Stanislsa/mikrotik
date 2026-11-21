from datetime import datetime, timezone
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base
import app.models


@pytest.fixture
def db_session():
    database_url = os.environ.get("TEST_DATABASE_URL")
    engine = create_engine(database_url or "sqlite://", connect_args={"check_same_thread": False} if not database_url else {}, poolclass=StaticPool if not database_url else None)
    if not database_url:
        Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine, expire_on_commit=False)()
    else:
        connection = engine.connect()
        transaction = connection.begin()
        session = sessionmaker(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")()
    try:
        yield session
    finally:
        session.close()
        if not database_url:
            Base.metadata.drop_all(engine)
        else:
            transaction.rollback()
            connection.close()
        engine.dispose()


@pytest.fixture
def utc_now():
    return datetime(2026, 10, 30, 10, 30, tzinfo=timezone.utc)
