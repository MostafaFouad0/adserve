from pydantic import BaseModel
from datetime import datetime

class AdServeEvent(BaseModel):
    campaign_id: str
    publisher_id: str
    country: str
    device: str
    interests: list[str]
    cost: float
    served_at: datetime
