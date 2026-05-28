"""FastAPI layer: thin, async, stateless.

Responsibilities: validate input, enqueue runs, stream/poll results. No agent logic here.
"""
import json
import uuid
from contextlib import asynccontextmanager

import redis.asyncio as redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.schemas.models import RunRequest, RunAccepted, RunResult
from app.workers.runner import QUEUE, _result_key, _channel


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    app.state.redis = redis.from_url(s.redis_url, decode_responses=True)
    yield
    await app.state.redis.aclose()


app = FastAPI(title="Agentic AI Platform", lifespan=lifespan)


@app.get("/health")
async def health():
    try:
        await app.state.redis.ping()
        return {"status": "ok"}
    except Exception:
        raise HTTPException(503, "redis unavailable")


@app.post("/runs", response_model=RunAccepted)
async def create_run(req: RunRequest):
    run_id = str(uuid.uuid4())
    job = {"run_id": run_id, "thread_id": req.thread_id, "message": req.message}
    await app.state.redis.rpush(QUEUE, json.dumps(job))
    await app.state.redis.hset(_result_key(run_id), mapping={"status": "queued"})
    return RunAccepted(run_id=run_id, thread_id=req.thread_id)


@app.get("/runs/{run_id}", response_model=RunResult)
async def get_run(run_id: str):
    data = await app.state.redis.hgetall(_result_key(run_id))
    if not data:
        raise HTTPException(404, "unknown run")
    return RunResult(run_id=run_id, thread_id=data.get("thread_id", ""),
                     status=data.get("status", "queued"),
                     answer=data.get("answer"), steps=int(data.get("steps", 0)),
                     error=data.get("error"))


@app.get("/runs/{run_id}/stream")
async def stream_run(run_id: str):
    """Server-Sent Events: relay worker progress to the client."""
    async def gen():
        pubsub = app.state.redis.pubsub()
        await pubsub.subscribe(_channel(run_id))
        try:
            async for msg in pubsub.listen():
                if msg["type"] != "message":
                    continue
                payload = msg["data"]
                yield f"data: {payload}\n\n"
                if json.loads(payload).get("status") == "complete":
                    break
        finally:
            await pubsub.unsubscribe(_channel(run_id))
    return StreamingResponse(gen(), media_type="text/event-stream")
