# AI Web Automation Testing Platform

AI-powered web automation testing platform with natural language test generation, Playwright execution, self-healing selectors, and MCP server integration.

## Quick Start

```bash
# 1. Clone and setup
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY

# 2. Start all services
docker-compose up --build

# 3. Access the platform
# Web UI: http://localhost
# API Docs: http://localhost/api/docs
# MCP: http://localhost/mcp
```

## Architecture

- **API** (FastAPI): REST API + MCP Streamable HTTP server
- **Worker** (Celery + Playwright): Test execution engine
- **Web** (Next.js): Dashboard, test editor, report viewer
- **Database** (Postgres 16): Test suites, cases, runs, artifacts
- **Queue** (Redis 7): Celery broker and result backend

## Documentation

- [Architecture](docs/architecture.md)
- [MCP Integration](docs/mcp-integration.md)
- [API Reference](docs/api.md)
- [Deployment](docs/deployment.md)

## License

MIT
