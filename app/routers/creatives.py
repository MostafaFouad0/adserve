from fastapi import UploadFile, status
from fastapi.routing import APIRouter

from app.controllers.creatives.creatives_controller import upload_creative
from app.models.pydantic.creatives import CreativeUploadResponse

router = APIRouter()


@router.post("/upload", status_code=status.HTTP_201_CREATED, response_model=CreativeUploadResponse)
async def upload_creative_endpoint(file: UploadFile) -> CreativeUploadResponse:
    return await upload_creative(file)
