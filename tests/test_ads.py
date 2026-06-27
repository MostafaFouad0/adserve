import json
import uuid
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

pytestmark = pytest.mark.asyncio

PUBLISHER_ID = str(uuid.uuid4())
CAMPAIGN_ID = str(uuid.uuid4())

AD_SERVE_PAYLOAD = {
    "publisher_id": PUBLISHER_ID,
    "user_context": {
        "country": "US",
        "device": "mobile",
        "interests": ["sports", "tech"],
    },
}

CAMPAIGN_REDIS_DATA = json.dumps({
    "advertiser_id": str(uuid.uuid4()),
    "name": "Summer Sale",
    "budget": 1000.0,
    "daily_budget": 100.0,
    "targeting": {
        "countries": ["US"],
        "interests": ["sports"],
        "devices": ["mobile"],
    },
    "creatives": [{"url": "https://cdn.example.com/banner.png", "type": "image"}],
    "start_date": "2026-07-01T00:00:00",
    "end_date": "2026-08-01T00:00:00",
})


def make_redis_mock(campaign_ids=None, campaign_raw=CAMPAIGN_REDIS_DATA, spend_total="0", spend_daily="0"):
    """Return a configured async Redis mock for the ads serve flow."""
    lock_ctx = MagicMock()
    lock_ctx.__aenter__ = AsyncMock(return_value=None)
    lock_ctx.__aexit__ = AsyncMock(return_value=False)

    redis_mock = AsyncMock()
    # Use explicit None check — empty set is falsy but is a valid "no campaigns" signal
    redis_mock.sunion = AsyncMock(return_value={CAMPAIGN_ID} if campaign_ids is None else campaign_ids)
    redis_mock.get = AsyncMock(side_effect=lambda key: (
        campaign_raw if key.startswith("campaign:") else
        spend_total if "total" in key else spend_daily
    ))
    redis_mock.lock = MagicMock(return_value=lock_ctx)
    redis_mock.incrbyfloat = AsyncMock(return_value=None)
    return redis_mock


class TestServeAd:
    async def test_serve_ad_success(self, client):
        redis_mock = make_redis_mock()

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.ads_controller.publish", new_callable=AsyncMock), \
             patch("app.controllers.ads.ads_controller.random.choice", return_value=CAMPAIGN_ID):

            response = await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        assert response.status_code == 200
        body = response.json()
        assert body["filled"] is True
        assert body["ad"]["campaign_id"] == CAMPAIGN_ID
        assert body["ad"]["creative"]["type"] == "image"

    async def test_serve_ad_no_matching_campaigns(self, client):
        redis_mock = make_redis_mock(campaign_ids=set())

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock):

            response = await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        assert response.status_code == 200
        body = response.json()
        assert body["filled"] is False
        assert body["ad"] is None

    async def test_serve_ad_campaign_missing_from_redis(self, client):
        redis_mock = make_redis_mock(campaign_raw=None)
        redis_mock.get = AsyncMock(return_value=None)

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.ads_controller.random.choice", return_value=CAMPAIGN_ID):

            response = await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        assert response.status_code == 200
        assert response.json()["filled"] is False

    async def test_serve_ad_budget_exceeded_returns_400(self, client):
        # total spend already at the budget ceiling
        redis_mock = make_redis_mock(spend_total="999.99")

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.ads_controller.random.choice", return_value=CAMPAIGN_ID):

            response = await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        assert response.status_code == 400
        assert response.json()["detail"]["type"] == "BAD_REQUEST"

    async def test_serve_ad_daily_budget_exceeded_returns_400(self, client):
        # daily spend already at the daily budget ceiling
        redis_mock = make_redis_mock(spend_total="0", spend_daily="99.99")

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.ads_controller.random.choice", return_value=CAMPAIGN_ID):

            response = await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        assert response.status_code == 400

    async def test_serve_ad_publishes_kafka_event(self, client):
        redis_mock = make_redis_mock()

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.ads_controller.publish", new_callable=AsyncMock) as mock_publish, \
             patch("app.controllers.ads.ads_controller.random.choice", return_value=CAMPAIGN_ID):

            await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        mock_publish.assert_called_once()
        topic, event = mock_publish.call_args[0]
        assert topic == "ad-serve-events"
        assert event.campaign_id == CAMPAIGN_ID
        assert event.publisher_id == PUBLISHER_ID

    async def test_serve_ad_increments_spend_counters(self, client):
        redis_mock = make_redis_mock()

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.ads_controller.publish", new_callable=AsyncMock), \
             patch("app.controllers.ads.ads_controller.random.choice", return_value=CAMPAIGN_ID):

            response = await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        assert response.status_code == 200
        # incrbyfloat called for total spend + daily spend (campaign has daily_budget set)
        assert redis_mock.incrbyfloat.await_count == 2

    async def test_serve_ad_missing_publisher_id_returns_422(self, client):
        payload = {
            "user_context": {
                "country": "US",
                "device": "mobile",
                "interests": ["sports"],
            }
        }
        response = await client.post("/ads/serve", json=payload)
        assert response.status_code == 422

    async def test_serve_ad_invalid_device_returns_422(self, client):
        payload = {**AD_SERVE_PAYLOAD, "user_context": {**AD_SERVE_PAYLOAD["user_context"], "device": "tablet"}}
        response = await client.post("/ads/serve", json=payload)
        assert response.status_code == 422

    async def test_serve_ad_missing_country_returns_422(self, client):
        payload = {
            "publisher_id": PUBLISHER_ID,
            "user_context": {"device": "mobile", "interests": ["sports"]},
        }
        response = await client.post("/ads/serve", json=payload)
        assert response.status_code == 422

    async def test_serve_ad_targets_correct_redis_keys(self, client):
        """Targeting keys must encode country:device:interest from the request context."""
        redis_mock = make_redis_mock(campaign_ids=set())

        with patch("app.controllers.ads.ads_controller.get_redis", return_value=redis_mock), \
             patch("app.controllers.ads.helpers.get_redis", return_value=redis_mock):

            await client.post("/ads/serve", json=AD_SERVE_PAYLOAD)

        called_keys = redis_mock.sunion.call_args[0]
        assert "targeting:US:mobile:sports" in called_keys
        assert "targeting:US:mobile:tech" in called_keys
