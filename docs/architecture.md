# Architecture

## System Overview

```
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│   Next.js   │      │   FastAPI   │      │   Celery    │
│   Web UI    │◄────►│  REST API   │◄────►│   Worker    │
│  (Port 3000)│      │ + MCP Server│      │  Playwright │
└─────────────┘      └──────┬──────┘      └─────────────┘
                            │
                     ┌──────┴──────┐
                     │   Postgres  │
                     │    Redis    │
                     └─────────────┘
```

## Components

### API Server
- FastAPI application serving both REST API and MCP Streamable HTTP
- JWT + API key authentication
- Pydantic validation
- Prometheus metrics

### Worker
- Celery task queue consumer
- Playwright browser automation
- LLM-assisted self-healing
- Artifact storage (local/S3)

### Supported LLM Providers
- Anthropic (Claude)
- OpenAI (GPT)
- Local (Ollama / OpenAI-compatible)
- 9Router (OpenAI-compatible router with auto-fallback)

### Web UI
- Next.js 14 with App Router
- Tailwind CSS + dark mode
- Real-time test execution monitoring

## Data Flow

1. User creates test case from natural language
2. LLM translates to executable steps
3. Test run is enqueued to Celery
4. Worker executes steps in Playwright
5. Results and artifacts are persisted
6. User views report via Web UI or MCP client
