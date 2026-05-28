"""Queue worker: executes agent graphs off the API request path.

Long, multi-step agent runs do NOT belong in request/response. The API enqueues a
job; workers (scaled on queue depth) pull and run it, writing status/result to Redis
and streaming intermediate steps over a pub/sub channel.
"""
import asyncio
import json
import redis.asyncio as redis
from langchain_core.messages import HumanMessage

from app.core.config import get_settings
from app.graph.builder import graph_session

QUEUE = "agent:runs"


def _result_key(run_id: str) -> str:
    return f"agent:result:{run_id}"


def _channel(run_id: str) -> str:
    return f"agent:stream:{run_id}"


async def _execute(r: redis.Redis, job: dict):
    run_id, thread_id, message = job["run_id"], job["thread_id"], job["message"]
    cfg = {"configurable": {"thread_id": thread_id},
           "recursion_limit": get_settings().graph_recursion_limit}
    await r.hset(_result_key(run_id), mapping={"status": "running"})

    answer, steps = "", 0
    try:
        async with graph_session() as graph:
            init = {"messages": [HumanMessage(content=message)]}
            # stream node-by-node so the API can relay progress via pub/sub
            async for event in graph.astream(init, cfg, stream_mode="values"):
                steps = event.get("step_count", steps)
                msgs = event.get("messages", [])
                if msgs:
                    await r.publish(_channel(run_id),
                                    json.dumps({"step": steps, "type": msgs[-1].type}))
                    if msgs[-1].type == "ai" and not getattr(msgs[-1], "tool_calls", None):
                        answer = msgs[-1].content
        await r.hset(_result_key(run_id),
                     mapping={"status": "done", "answer": answer, "steps": steps})
    except Exception as e:  # noqa: BLE001 - surface failure as job state
        await r.hset(_result_key(run_id), mapping={"status": "error", "error": str(e)})
    finally:
        await r.publish(_channel(run_id), json.dumps({"status": "complete"}))


async def worker_loop():
    s = get_settings()
    r = redis.from_url(s.redis_url, decode_responses=True)
    print("worker: waiting for jobs...")
    while True:
        _, raw = await r.blpop(QUEUE)          # blocking pop
        asyncio.create_task(_execute(r, json.loads(raw)))


if __name__ == "__main__":
    asyncio.run(worker_loop())
