from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import flights, aerosync, data, dashboard, resources
from app.agents.vectorstore import ingest_regulations


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ingest_regulations()
    yield


app = FastAPI(
    title="Aerosync",
    description="Multi-agent flight disruption operations platform.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this before any real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(flights.router)
app.include_router(aerosync.router)
app.include_router(data.router)
app.include_router(dashboard.router)
app.include_router(resources.router)


@app.get("/health")
def health():
    return {"status": "ok"}
