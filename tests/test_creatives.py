import io
from unittest.mock import AsyncMock, patch

import pytest

pytestmark = pytest.mark.asyncio

S3_ENDPOINT = "https://abcdefgh.storage.supabase.co"
BUCKET_NAME = "creatives"


def make_settings_mock():
    mock = type("Settings", (), {
        "s3_endpoint_url": S3_ENDPOINT,
        "s3_bucket_name": BUCKET_NAME,
    })()
    return mock


class TestUploadCreative:
    async def test_upload_returns_key_and_url(self, client):
        with patch("app.controllers.creatives.creatives_controller.upload_fileobj", new_callable=AsyncMock) as mock_upload, \
             patch("app.controllers.creatives.creatives_controller.settings", make_settings_mock()):

            response = await client.post(
                "/creatives/upload",
                files={"file": ("banner.png", io.BytesIO(b"fake-image-data"), "image/png")},
            )

        assert response.status_code == 201
        body = response.json()
        assert "banner.png" in body["key"]
        assert body["url"].startswith("https://abcdefgh.supabase.co/storage/v1/object/public/creatives/")
        assert "banner.png" in body["url"]
        mock_upload.assert_called_once()

    async def test_upload_key_is_unique_per_call(self, client):
        with patch("app.controllers.creatives.creatives_controller.upload_fileobj", new_callable=AsyncMock), \
             patch("app.controllers.creatives.creatives_controller.settings", make_settings_mock()):

            r1 = await client.post(
                "/creatives/upload",
                files={"file": ("banner.png", io.BytesIO(b"data1"), "image/png")},
            )
            r2 = await client.post(
                "/creatives/upload",
                files={"file": ("banner.png", io.BytesIO(b"data2"), "image/png")},
            )

        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["key"] != r2.json()["key"]

    async def test_upload_passes_file_bytes_to_s3(self, client):
        file_content = b"real-image-bytes"

        with patch("app.controllers.creatives.creatives_controller.upload_fileobj", new_callable=AsyncMock) as mock_upload, \
             patch("app.controllers.creatives.creatives_controller.settings", make_settings_mock()):

            await client.post(
                "/creatives/upload",
                files={"file": ("photo.jpg", io.BytesIO(file_content), "image/jpeg")},
            )

        data_arg, key_arg = mock_upload.call_args[0]
        assert data_arg == file_content
        assert "photo.jpg" in key_arg

    async def test_upload_url_strips_storage_supabase_domain(self, client):
        """The public URL must use .supabase.co, not .storage.supabase.co."""
        with patch("app.controllers.creatives.creatives_controller.upload_fileobj", new_callable=AsyncMock), \
             patch("app.controllers.creatives.creatives_controller.settings", make_settings_mock()):

            response = await client.post(
                "/creatives/upload",
                files={"file": ("ad.png", io.BytesIO(b"x"), "image/png")},
            )

        url = response.json()["url"]
        assert ".storage.supabase.co" not in url
        assert "abcdefgh.supabase.co" in url

    async def test_upload_missing_file_returns_422(self, client):
        response = await client.post("/creatives/upload")
        assert response.status_code == 422

    async def test_upload_s3_failure_returns_500(self, client_no_raise):
        with patch("app.controllers.creatives.creatives_controller.upload_fileobj", new_callable=AsyncMock) as mock_upload, \
             patch("app.controllers.creatives.creatives_controller.settings", make_settings_mock()):

            mock_upload.side_effect = Exception("S3 unavailable")

            response = await client_no_raise.post(
                "/creatives/upload",
                files={"file": ("banner.png", io.BytesIO(b"data"), "image/png")},
            )

        assert response.status_code == 500
