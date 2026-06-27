from uuid import uuid4

from fastapi import UploadFile

from app.infra.s3.s3 import upload_fileobj
from app.models.pydantic.creatives import CreativeUploadResponse
from app.settings import settings


async def upload_creative(file: UploadFile) -> CreativeUploadResponse:
    key = f"{uuid4()}:{file.filename}"
    data = await file.read()
    await upload_fileobj(data, key)
    project_ref = settings.s3_endpoint_url.split(".storage.supabase.co")[0].removeprefix("https://")
    public_url = f"https://{project_ref}.supabase.co/storage/v1/object/public/{settings.s3_bucket_name}/{key}"
    return CreativeUploadResponse(
        key=key,
        url=public_url,
    )
