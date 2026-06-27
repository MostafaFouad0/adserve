from typing import Optional

from pydantic import BaseModel

from app.models.pydantic.campaign import CampaignCreative
from app.models.pydantic.common import Devices

class UserContext(BaseModel):
    country: str
    device: Devices
    interests: list[str]


class AdServeRequest(BaseModel):
    publisher_id: str
    user_context: UserContext

class AdInfo(BaseModel):
    campaign_id:str
    creative:CampaignCreative

class AdServeResponse(BaseModel):
    filled:bool
    ad:Optional[AdInfo] = None