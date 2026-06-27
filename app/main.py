from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app import routers
from app.infra.db.db import AsyncSessionFactory, check_connection
from contextlib import asynccontextmanager

from app.infra.redis.redis import close_pool
from app.infra.kafka.broker import broker
import app.infra.kafka.consumer  # registers kafka subscribers

origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
]
async def init_app(app:FastAPI):
    async with AsyncSessionFactory() as session:
        await check_connection(session)

@asynccontextmanager
async def lifespan(market_app: FastAPI):
    await init_app(market_app)
    await broker.start()
    yield
    await broker.stop()
    await close_pool()


app = FastAPI(
    title="AdServe",
    version="1.0",
    lifespan=lifespan
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"msg": "Internal server error", "type": "INTERNAL_SERVER_ERROR"},
    )


app.include_router(routers.campaigns_router, prefix="/campaigns", tags=["campaigns"])
app.include_router(routers.ads_router, prefix="/ads", tags=["ads"])
app.include_router(routers.creatives_router, prefix="/creatives", tags=["creatives"])


if __name__=='__main__':
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)