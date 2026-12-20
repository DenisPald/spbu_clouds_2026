import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from . import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    await asyncio.to_thread(db.wait_until_ready)
    yield


app = FastAPI(
    title="docker-db-demo entry point",
    version="1.0.0",
    description="Entry point that reads and writes records in the database container.",
    lifespan=lifespan,
)


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


def unavailable() -> HTTPException:
    return HTTPException(status_code=503, detail="database unavailable")


@app.get("/health")
def health():
    try:
        with db.connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        return JSONResponse(status_code=503, content={"status": "error", "db": "unavailable"})
    return {"status": "ok", "db": "ok"}


@app.get("/items")
def list_items():
    try:
        with db.connection() as conn:
            rows = conn.execute(
                "SELECT id, name, created_at FROM items ORDER BY id DESC"
            ).fetchall()
    except psycopg.OperationalError as exc:
        raise unavailable() from exc
    return rows


@app.get("/items/{item_id}")
def get_item(item_id: int):
    try:
        with db.connection() as conn:
            row = conn.execute(
                "SELECT id, name, created_at FROM items WHERE id = %s", (item_id,)
            ).fetchone()
    except psycopg.OperationalError as exc:
        raise unavailable() from exc

    if row is None:
        raise HTTPException(status_code=404, detail="item not found")
    return row


@app.post("/items", status_code=201)
def create_item(payload: ItemCreate):
    try:
        with db.connection() as conn:
            row = conn.execute(
                "INSERT INTO items (name) VALUES (%s) RETURNING id, name, created_at",
                (payload.name,),
            ).fetchone()
    except psycopg.OperationalError as exc:
        raise unavailable() from exc
    return row


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html")
