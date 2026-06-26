from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from app.settings import settings
from sqlalchemy import text

engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_size=10,
    max_overflow=20,
)

AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def check_connection(session:AsyncSession):
    try:
        result = await session.scalar(text("SELECT 1"))
        if result == 1:
            print("Database is reachable.")
    except Exception as e:
        print(f"Connection failed: {e}")