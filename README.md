# Agentic AI Platform — Reference Architecture

Production-oriented scaffold combining **FastAPI + LangGraph + LangChain + LlamaIndex + MCP**, designed for stateless horizontal scaling in the cloud.

## Design summary

```
API Layer (FastAPI, async, SSE streaming)
   │  enqueue long runs
   ▼
Orchestration (LangGraph + Postgres checkpointer)   ← durable, resumable state
   │
   ├── Tools         → MCP servers over streamable HTTP
   ├── Retrieval     → LlamaIndex + vector DB (pgvector/Qdrant)
   └── LLM           → LangChain provider abstraction
   │
State/Memory: Postgres (checkpoints) + Redis (cache, queue)
Observability: OpenTelemetry / LangFuse
```

### Why each piece
- **LangGraph** owns control flow as an explicit, checkpointed state machine — crash-recoverable, supports human-in-the-loop interrupts.
- **LangChain** is used *only* for model abstraction + structured output, not orchestration.
- **LlamaIndex** is exposed to the agent as a retrieval *tool*; ingestion runs as a separate batch job.
- **MCP servers** are independent networked services (one bounded context each), so tools deploy and scale separately.
- **Workers** run agent graphs off the request path via a queue; the API returns a `run_id` and streams results.

## Layout

```
app/
  api/            FastAPI routes (run, stream, health)
  core/           settings, dependencies, lifespan
  graph/          LangGraph definition, nodes, state
  tools/          MCP client wiring → LangChain tools
  retrieval/      LlamaIndex ingestion + query engine
  llm/            provider factory, structured output helpers
  workers/        async queue worker that executes graphs
  observability/  tracing/metrics setup
  schemas/        Pydantic request/response/state models
mcp_servers/
  search_server/  example MCP server (streamable HTTP)
deploy/
  docker/         Dockerfiles + compose
  k8s/            manifests (api, worker, mcp, hpa)
```

## Run locally

```bash
cp .env.example .env          # fill in keys
docker compose -f deploy/docker/docker-compose.yml up --build
# API on :8000, MCP search server on :9000
```

## Key scaling decisions
- Stateless API + worker pods; all state in Postgres/Redis → scale to N replicas.
- Autoscale workers on **queue depth**, not CPU (HPA example in deploy/k8s).
- Async end-to-end; bounded LLM concurrency via semaphore; retries with backoff.
- MCP, ingestion, API, and workers are independent deployables.
