from pydantic import BaseModel


class CreativeUploadResponse(BaseModel):
    key: str
    url: str
