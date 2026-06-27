from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import routers
from app.infra.db.db import AsyncSessionFactory, check_connection
from contextlib import asynccontextmanager

from app.infra.redis.redis import close_pool

origins = [
    "http://localhost:3000",  # React
    "http://localhost:5173",  # Vite
    "http://127.0.0.1:3000",
]
async def init_app(app:FastAPI):
    async with AsyncSessionFactory() as session:
        await check_connection(session)

@asynccontextmanager
async def lifespan(market_app: FastAPI):
    await init_app(market_app)
    yield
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

app.include_router(routers.campaigns_router, prefix="/campaigns", tags=["campaigns"])
app.include_router(routers.ads_router, prefix="/ads", tags=["ads"])


if __name__=='__main__':
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)