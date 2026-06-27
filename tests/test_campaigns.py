import pytest

from tests.conftest import CAMPAIGN_ID, CAMPAIGN_PAYLOAD, make_campaign_db
from app.models.pydantic.campaign import CampaignStatus


pytestmark = pytest.mark.asyncio


class TestCreateCampaign:
    async def test_create_campaign_success(self, client, mock_campaign_repo):
        db_campaign = make_campaign_db(status="draft")
        mock_campaign_repo.create.return_value = db_campaign

        response = await client.post("/campaigns/", json=CAMPAIGN_PAYLOAD)

        assert response.status_code == 201
        body = response.json()
        assert body["id"] == str(db_campaign.id)
        assert body["advertiser_id"] == str(db_campaign.advertiser_id)
        assert body["name"] == "Test Campaign"
        assert body["budget"] == 1000.0
        assert body["daily_budget"] == 100.0
        assert body["status"] == "draft"
        assert body["targeting"]["countries"] == ["US", "EG"]
        assert body["targeting"]["devices"] == ["mobile", "desktop"]
        assert len(body["creatives"]) == 1
        assert body["creatives"][0]["type"] == "image"
        mock_campaign_repo.create.assert_called_once()

    async def test_create_campaign_without_daily_budget(self, client, mock_campaign_repo):
        db_campaign = make_campaign_db()
        db_campaign.daily_budget = None
        mock_campaign_repo.create.return_value = db_campaign

        payload = {**CAMPAIGN_PAYLOAD, "daily_budget": None}
        response = await client.post("/campaigns/", json=payload)

        assert response.status_code == 201
        assert response.json()["daily_budget"] is None

    async def test_create_campaign_missing_required_fields(self, client, mock_campaign_repo):
        response = await client.post("/campaigns/", json={})
        assert response.status_code == 422

    async def test_create_campaign_invalid_creative_type(self, client, mock_campaign_repo):
        payload = {
            **CAMPAIGN_PAYLOAD,
            "creatives": [{"url": "https://example.com/video.mp4", "type": "video"}],
        }
        response = await client.post("/campaigns/", json=payload)
        assert response.status_code == 422

    async def test_create_campaign_invalid_device(self, client, mock_campaign_repo):
        payload = {
            **CAMPAIGN_PAYLOAD,
            "targeting": {**CAMPAIGN_PAYLOAD["targeting"], "devices": ["tablet"]},
        }
        response = await client.post("/campaigns/", json=payload)
        assert response.status_code == 422

    async def test_create_campaign_invalid_date_format(self, client, mock_campaign_repo):
        payload = {**CAMPAIGN_PAYLOAD, "start_date": "not-a-date"}
        response = await client.post("/campaigns/", json=payload)
        assert response.status_code == 422

    async def test_create_campaign_negative_budget(self, client, mock_campaign_repo):
        """Repo is called — budget validation is a business rule not enforced by pydantic here."""
        db_campaign = make_campaign_db()
        db_campaign.budget = -500.0
        mock_campaign_repo.create.return_value = db_campaign

        payload = {**CAMPAIGN_PAYLOAD, "budget": -500.0}
        response = await client.post("/campaigns/", json=payload)
        # FastAPI/pydantic passes it through; the repo layer would reject it in real DB
        assert response.status_code == 422


class TestChangeCampaignStatus:
    async def test_activate_draft_campaign(self, client, mock_campaign_repo, mock_redis):
        draft_campaign = make_campaign_db(status="draft")
        active_campaign = make_campaign_db(status="active")

        mock_campaign_repo.get_by_id.return_value = draft_campaign
        mock_campaign_repo.update_status.return_value = active_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "active"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["id"] == CAMPAIGN_ID
        assert body["status"] == "active"
        mock_campaign_repo.get_by_id.assert_called_once_with(CAMPAIGN_ID)
        mock_campaign_repo.update_status.assert_called_once_with(CAMPAIGN_ID, CampaignStatus.ACTIVE)

    async def test_pause_active_campaign(self, client, mock_campaign_repo, mock_redis):
        active_campaign = make_campaign_db(status="active")
        paused_campaign = make_campaign_db(status="paused")

        mock_campaign_repo.get_by_id.return_value = active_campaign
        mock_campaign_repo.update_status.return_value = paused_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "paused"},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "paused"

    async def test_complete_active_campaign(self, client, mock_campaign_repo, mock_redis):
        active_campaign = make_campaign_db(status="active")
        completed_campaign = make_campaign_db(status="completed")

        mock_campaign_repo.get_by_id.return_value = active_campaign
        mock_campaign_repo.update_status.return_value = completed_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "completed"},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "completed"

    async def test_campaign_not_found_returns_400(self, client, mock_campaign_repo):
        mock_campaign_repo.get_by_id.return_value = None

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "active"},
        )

        assert response.status_code == 400
        body = response.json()
        assert body["detail"]["msg"] == "Campaign Not Found"
        assert body["detail"]["type"] == "BAD_REQUEST"

    async def test_same_status_returns_400(self, client, mock_campaign_repo):
        draft_campaign = make_campaign_db(status="draft")
        mock_campaign_repo.get_by_id.return_value = draft_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "draft"},
        )

        assert response.status_code == 400
        body = response.json()
        assert body["detail"]["msg"] == "Status can't be changed"

    async def test_completed_campaign_cannot_change_status(self, client, mock_campaign_repo):
        completed_campaign = make_campaign_db(status="completed")
        mock_campaign_repo.get_by_id.return_value = completed_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "active"},
        )

        assert response.status_code == 400
        body = response.json()
        assert body["detail"]["msg"] == "Status can't be changed"

    async def test_invalid_status_value_returns_422(self, client, mock_campaign_repo):
        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "invalid_status"},
        )
        assert response.status_code == 422

    async def test_missing_id_returns_422(self, client, mock_campaign_repo):
        response = await client.patch(
            "/campaigns/status",
            json={"status": "active"},
        )
        assert response.status_code == 422

    async def test_activate_campaign_writes_to_redis(self, client, mock_campaign_repo, mock_redis):
        """Activating a campaign must push campaign data into Redis."""
        draft_campaign = make_campaign_db(status="draft")
        active_campaign = make_campaign_db(status="active")

        mock_campaign_repo.get_by_id.return_value = draft_campaign
        mock_campaign_repo.update_status.return_value = active_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "active"},
        )

        assert response.status_code == 200
        mock_redis.pipeline.assert_called()

    async def test_deactivating_active_campaign_removes_from_redis(
        self, client, mock_campaign_repo, mock_redis
    ):
        """Pausing/completing an active campaign must clean up Redis."""
        active_campaign = make_campaign_db(status="active")
        paused_campaign = make_campaign_db(status="paused")

        mock_campaign_repo.get_by_id.return_value = active_campaign
        mock_campaign_repo.update_status.return_value = paused_campaign

        response = await client.patch(
            "/campaigns/status",
            json={"id": CAMPAIGN_ID, "status": "paused"},
        )

        assert response.status_code == 200
        mock_redis.pipeline.assert_called()
