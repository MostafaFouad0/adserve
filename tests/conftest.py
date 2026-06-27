import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport


# ---------------------------------------------------------------------------
# Shared test data
# ---------------------------------------------------------------------------

CAMPAIGN_ID = str(uuid.uuid4())
ADVERTISER_ID = str(uuid.uuid4())

CAMPAIGN_PAYLOAD = {
    "advertiser_id": ADVERTISER_ID,
    "name": "Test Campaign",
    "budget": 1000.0,
    "daily_budget": 100.0,
    "targeting": {
        "countries": ["US", "EG"],
        "interests": ["sports", "tech"],
        "devices": ["mobile", "desktop"],
    },
    "creatives": [{"url": "https://example.com/banner.png", "type": "image"}],
    "start_date": "2026-07-01T00:00:00",
    "end_date": "2026-08-01T00:00:00",
}


def make_campaign_db(status: str = "draft") -> SimpleNamespace:
    """Return a plain namespace that mimics a Campaign ORM row."""
    return SimpleNamespace(
        id=uuid.UUID(CAMPAIGN_ID),
        advertiser_id=uuid.UUID(ADVERTISER_ID),
        name="Test Campaign",
        budget=1000.0,
        daily_budget=100.0,
        targets={
            "countries": ["US", "EG"],
            "interests": ["sports", "tech"],
            "devices": ["mobile", "desktop"],
        },
        creatives=[{"url": "https://example.com/banner.png", "type": "image"}],
        start_date=datetime(2026, 7, 1).date(),
        end_date=datetime(2026, 8, 1).date(),
        status=status,
        created_at=datetime(2026, 6, 1),
        updated_at=datetime(2026, 6, 1),
    )


@pytest.fixture()
def app():
    """Return the FastAPI app with lifespan bypassed."""
    from contextlib import asynccontextmanager
    from fastapi import FastAPI

    @asynccontextmanager
    async def noop_lifespan(_app: FastAPI):
        yield

    from app.main import app as _app
    _app.router.lifespan_context = noop_lifespan
    return _app


@pytest_asyncio.fixture()
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest_asyncio.fixture()
async def client_no_raise(app):
    """Client that surfaces 5xx responses instead of raising the exception."""
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.fixture()
def mock_campaign_repo():
    """Patch CampaignRepo so no DB is needed."""
    with patch("app.controllers.campaigns.campaign_controller.CampaignRepo") as repo_cls, \
         patch("app.controllers.campaigns.helpers.CampaignRepo") as helpers_repo_cls:
        instance = AsyncMock()
        repo_cls.return_value = instance
        helpers_repo_cls.return_value = instance
        yield instance


@pytest.fixture()
def mock_redis():
    """Patch get_redis so no Redis connection is needed."""
    pipeline_mock = MagicMock()
    pipeline_mock.__aenter__ = AsyncMock(return_value=pipeline_mock)
    pipeline_mock.__aexit__ = AsyncMock(return_value=False)
    # pipe.set/sadd/delete/srem are sync (they queue); only execute is async
    pipeline_mock.execute = AsyncMock(return_value=None)

    redis_mock = MagicMock()
    redis_mock.pipeline.return_value = pipeline_mock

    with patch("app.controllers.campaigns.helpers.get_redis", return_value=redis_mock):
        yield redis_mock
