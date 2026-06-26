from fastapi import HTTPException
from enum import StrEnum
from pydantic import BaseModel
from pydantic import ConfigDict
from datetime import datetime



def convert_datetime_to_timestamp(dt: datetime | None) -> str | None:
    return dt.isoformat() + "Z" if dt else None

class ErrorTypes(StrEnum):
    BAD_REQUEST = "BAD_REQUEST"
    NOT_FOUND = "NOT_FOUND"


class Config(BaseModel):
    model_config = ConfigDict(
        json_encoders={datetime: convert_datetime_to_timestamp},
    )


class ErrorResponse(Config):
    msg: str
    type: ErrorTypes

class CampaignNotFound(Exception):
    pass


def create_exception(error_type: ErrorTypes, message: str, status_code: int):
    return HTTPException(
        status_code=status_code,
        detail=ErrorResponse(msg=message, type=error_type).model_dump(),
    )
