# MCP Integration

This platform exposes an MCP (Model Context Protocol) server over HTTP Streamable transport at `http://localhost/mcp`.

## Connecting Claude Desktop

Add to your Claude Desktop config:

```json
{
  "mcpServers": {
    "ai-test-platform": {
      "url": "http://localhost/mcp",
      "headers": {
        "X-API-Key": "your-api-key"
      }
    }
  }
}
```

## Available Tools

- `create_test_suite(name, description, base_url)`
- `create_test_case(suite_id, name, natural_language_spec)`
- `run_test(test_id, browser, headless, env_vars)`
- `get_run_status(run_id)`
- `get_run_report(run_id)`
- `list_tests(suite_id?)`
- `list_runs(test_id?, status?)`
- `analyze_failure(run_id)`
- `self_heal_test(test_id, run_id)`

## Example

```python
# Create and run a test
suite = create_test_suite("My App", "E2E tests", "https://example.com")
test = create_test_case(suite.suite_id, "Login flow", "Click login, enter credentials, click submit")
run = run_test(test.test_id)
report = get_run_report(run.run_id)
```
