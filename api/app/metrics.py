from prometheus_client import Counter, Histogram

# Test execution metrics
test_runs_total = Counter(
    "test_runs_total",
    "Total number of test runs",
    ["status", "browser"],
)

test_run_duration_seconds = Histogram(
    "test_run_duration_seconds",
    "Duration of test runs in seconds",
    ["browser"],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0],
)

# LLM metrics
llm_requests_total = Counter(
    "llm_requests_total",
    "Total number of LLM API requests",
    ["provider", "status"],
)

llm_request_duration_seconds = Histogram(
    "llm_request_duration_seconds",
    "Duration of LLM API requests in seconds",
    ["provider", "operation"],
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

# Self-healing metrics
healing_attempts_total = Counter(
    "healing_attempts_total",
    "Total number of self-healing attempts",
    ["strategy", "success"],
)

# Celery task metrics
celery_tasks_total = Counter(
    "celery_tasks_total",
    "Total number of Celery tasks",
    ["task_name", "status"],
)

# API request metrics
api_requests_total = Counter(
    "api_requests_total",
    "Total number of API requests",
    ["method", "path", "status_code"],
)
