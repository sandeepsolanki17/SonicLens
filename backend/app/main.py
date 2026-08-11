from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.services.state import state
from app.api.routes import info, recommend


@asynccontextmanager
async def lifespan(app: FastAPI):
    state.load()
    yield


app = FastAPI(
    title="SonicLens API",
    description="Personalized Audio Product Intelligence Platform -- recommendation engine API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(info.router, prefix="/api", tags=["info"])
app.include_router(recommend.router, prefix="/api", tags=["recommend"])


@app.get("/")
def root():
    return {"service": "SonicLens API", "docs": "/docs"}
