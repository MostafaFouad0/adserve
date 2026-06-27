import asyncio
from functools import partial
from io import BytesIO

import boto3
from botocore.client import BaseClient

from app.settings import settings

_client: BaseClient | None = None


def get_s3() -> BaseClient:
    global _client
    if _client is None:
        _client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
        )
    return _client


async def upload_fileobj(data: bytes, key: str) -> None:
    s3 = get_s3()
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(
        None,
        partial(s3.upload_fileobj, BytesIO(data), settings.s3_bucket_name, key),
    )
