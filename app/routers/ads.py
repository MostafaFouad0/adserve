from fastapi.routing import APIRouter
from fastapi import status

from app.controllers.ads.ads_controller import serve_ad
from app.models.pydantic.ads import AdServeRequest, AdServeResponse

router = APIRouter()

@router.post("/serve", status_code=status.HTTP_200_OK, response_model=AdServeResponse)
async def serve_ads(request_info: AdServeRequest) -> AdServeResponse:
    return await serve_ad(request_info)