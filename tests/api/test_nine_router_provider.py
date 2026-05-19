import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.llm.base import get_provider
from app.llm.nine_router_provider import NineRouterProvider
from app.llm.openai_compatible import OpenAICompatibleProvider


@pytest.fixture
def mock_nine_router_settings():
    with patch("app.llm.nine_router_provider.settings") as s:
        s.nine_router_api_key = "test-api-key"
        s.nine_router_base_url = "http://test-router/v1"
        s.nine_router_model = "test-model"
        yield s


@pytest.fixture
def mock_base_settings():
    with patch("app.config.settings") as s:
        s.llm_provider = "9router"
        s.nine_router_api_key = "test-api-key"
        s.nine_router_base_url = "http://test-router/v1"
        s.nine_router_model = "test-model"
        yield s


def test_get_provider_returns_nine_router(mock_base_settings):
    with patch("app.llm.nine_router_provider.AsyncOpenAI"):
        provider = get_provider()
    assert isinstance(provider, NineRouterProvider)


def test_nine_router_provider_init(mock_nine_router_settings):
    mock_client_class = MagicMock()
    with patch("app.llm.nine_router_provider.AsyncOpenAI", mock_client_class):
        provider = NineRouterProvider()

    mock_client_class.assert_called_once_with(
        api_key="test-api-key",
        base_url="http://test-router/v1",
    )
    assert provider.model == "test-model"
    assert provider.provider_name == "9router"


@pytest.mark.asyncio
async def test_call_success(mock_nine_router_settings):
    mock_client = MagicMock()
    mock_create = AsyncMock()
    mock_create.return_value.choices = [MagicMock()]
    mock_create.return_value.choices[0].message.content = '{"result": "ok"}'
    mock_client.chat.completions.create = mock_create

    with patch("app.llm.openai_compatible.llm_requests_total") as mock_req_total, \
         patch("app.llm.openai_compatible.llm_request_duration_seconds") as mock_dur:
        provider = NineRouterProvider.__new__(NineRouterProvider)
        provider.client = mock_client
        provider.model = "test-model"
        provider.provider_name = "9router"

        result = await provider._call(
            "generate_steps", "spec_to_steps", spec="test spec", base_url="http://example.com"
        )

    mock_create.assert_awaited_once()
    call_kwargs = mock_create.await_args.kwargs
    assert call_kwargs["model"] == "test-model"
    assert call_kwargs["messages"][0]["role"] == "user"
    assert "test spec" in call_kwargs["messages"][0]["content"]
    assert call_kwargs["response_format"] == {"type": "json_object"}

    assert result == {"result": "ok"}
    mock_req_total.labels.assert_called_with(provider="9router", status="success")
    mock_req_total.labels.return_value.inc.assert_called_once()
    mock_dur.labels.assert_called_with(provider="9router", operation="generate_steps")
    mock_dur.labels.return_value.observe.assert_called_once()


@pytest.mark.asyncio
async def test_call_error_metrics(mock_nine_router_settings):
    mock_client = MagicMock()
    mock_create = AsyncMock(side_effect=Exception("API error"))
    mock_client.chat.completions.create = mock_create

    with patch("app.llm.openai_compatible.llm_requests_total") as mock_req_total, \
         patch("app.llm.openai_compatible.llm_request_duration_seconds") as mock_dur:
        provider = NineRouterProvider.__new__(NineRouterProvider)
        provider.client = mock_client
        provider.model = "test-model"
        provider.provider_name = "9router"

        with pytest.raises(Exception, match="API error"):
            await provider._call("analyze_failure", "failure_analysis", run_context={})

    mock_req_total.labels.assert_called_with(provider="9router", status="error")
    mock_req_total.labels.return_value.inc.assert_called_once()
    mock_dur.labels.assert_called_with(provider="9router", operation="analyze_failure")
    mock_dur.labels.return_value.observe.assert_called_once()


@pytest.mark.asyncio
async def test_generate_steps_delegates():
    with patch.object(
        OpenAICompatibleProvider, "_call", new_callable=AsyncMock
    ) as mock_call:
        mock_call.return_value = {"steps": [{"id": "step-1"}]}
        provider = NineRouterProvider.__new__(NineRouterProvider)
        result = await provider.generate_steps("spec", "http://example.com")

    mock_call.assert_awaited_once_with(
        "generate_steps", "spec_to_steps", spec="spec", base_url="http://example.com"
    )
    assert result == [{"id": "step-1"}]


@pytest.mark.asyncio
async def test_generate_steps_returns_list_directly():
    with patch.object(
        OpenAICompatibleProvider, "_call", new_callable=AsyncMock
    ) as mock_call:
        mock_call.return_value = [{"id": "step-1"}]
        provider = NineRouterProvider.__new__(NineRouterProvider)
        result = await provider.generate_steps("spec", "http://example.com")

    assert result == [{"id": "step-1"}]


@pytest.mark.asyncio
async def test_analyze_failure_delegates():
    with patch.object(
        OpenAICompatibleProvider, "_call", new_callable=AsyncMock
    ) as mock_call:
        mock_call.return_value = {"analysis": "bad"}
        provider = NineRouterProvider.__new__(NineRouterProvider)
        result = await provider.analyze_failure({"error": "oops"})

    mock_call.assert_awaited_once_with(
        "analyze_failure", "failure_analysis", run_context={"error": "oops"}
    )
    assert result == {"analysis": "bad"}


@pytest.mark.asyncio
async def test_heal_selector_delegates():
    with patch.object(
        OpenAICompatibleProvider, "_call", new_callable=AsyncMock
    ) as mock_call:
        mock_call.return_value = {"selector": "#new"}
        provider = NineRouterProvider.__new__(NineRouterProvider)
        result = await provider.heal_selector("<div></div>", "click button", "#old")

    mock_call.assert_awaited_once_with(
        "heal_selector",
        "selector_heal",
        dom_snippet="<div></div>",
        intent="click button",
        failed_selector="#old",
    )
    assert result == {"selector": "#new"}
