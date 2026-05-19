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


@pytest.fixture
def provider(mock_nine_router_settings):
    yield NineRouterProvider()


def _mock_chat_response(content: str):
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = content
    return response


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
async def test_call_success(provider):
    mock_response = _mock_chat_response('{"result": "ok"}')

    with patch("app.llm.openai_compatible.llm_requests_total") as mock_req_total, \
         patch("app.llm.openai_compatible.llm_request_duration_seconds") as mock_dur, \
         patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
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
async def test_call_error_metrics(provider):
    with patch("app.llm.openai_compatible.llm_requests_total") as mock_req_total, \
         patch("app.llm.openai_compatible.llm_request_duration_seconds") as mock_dur, \
         patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = Exception("API error")

        with pytest.raises(Exception, match="API error"):
            await provider._call("analyze_failure", "failure_analysis", run_context={})

    mock_req_total.labels.assert_called_with(provider="9router", status="error")
    mock_req_total.labels.return_value.inc.assert_called_once()
    mock_dur.labels.assert_called_with(provider="9router", operation="analyze_failure")
    mock_dur.labels.return_value.observe.assert_called_once()


@pytest.mark.asyncio
async def test_generate_steps_delegates(provider):
    mock_response = _mock_chat_response('{"steps": [{"id": "step-1"}]}')

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        result = await provider.generate_steps("spec", "http://example.com")

    assert result == [{"id": "step-1"}]


@pytest.mark.asyncio
async def test_generate_steps_returns_list_directly(provider):
    mock_response = _mock_chat_response('[{"id": "step-1"}]')

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        result = await provider.generate_steps("spec", "http://example.com")

    assert result == [{"id": "step-1"}]


@pytest.mark.asyncio
async def test_generate_steps_fallback_returns_empty_list(provider):
    mock_response = _mock_chat_response('{"foo": "bar"}')

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        result = await provider.generate_steps("spec", "http://example.com")

    assert result == []


@pytest.mark.asyncio
async def test_analyze_failure_delegates(provider):
    mock_response = _mock_chat_response('{"analysis": "bad"}')

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        result = await provider.analyze_failure({"error": "oops"})

    assert result == {"analysis": "bad"}


@pytest.mark.asyncio
async def test_heal_selector_delegates(provider):
    mock_response = _mock_chat_response('{"selector": "#new"}')

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        result = await provider.heal_selector("<div></div>", "click button", "#old")

    assert result == {"selector": "#new"}
