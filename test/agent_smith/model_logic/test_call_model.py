from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from agent_smith.model_logic import call_model
from agent_smith.model_logic.model_config import ModelConfig
from agent_smith.model_logic.call_model import (
    LLM,
    InvalidApiKeyException,
    ModelProvider,
    NoPreviousCallException,
)

ENV_VARS = {
    ModelProvider.GEMINI: "GEMINI_API",
    ModelProvider.GROQ: "GROQ_API",
    ModelProvider.OPEN_ROUTER: "OPEN_ROUTER_API",
}


def make_response(content: str | None="hi", finish_reason="stop", total_tokens=42):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content),
                finish_reason=finish_reason,
            )
        ],
        usage=SimpleNamespace(total_tokens=total_tokens),
    )


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    monkeypatch.setattr(call_model, "load_env", lambda *a, **k: None)
    for var in ENV_VARS.values():
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def fake_openai(monkeypatch):
    openai_cls = MagicMock()
    openai_cls.return_value.chat.completions.create.return_value = make_response()
    monkeypatch.setattr(call_model, "OpenAI", openai_cls)
    return openai_cls


@pytest.fixture
def create(fake_openai):
    return fake_openai.return_value.chat.completions.create


@pytest.fixture
def llm(monkeypatch, fake_openai):
    monkeypatch.setenv("GROQ_API", "key")
    return LLM(ModelProvider.GROQ, model="test-model")


# --- ModelProvider ---------------------------------------------------------

def test_provider_base_urls():
    assert ModelProvider.GROQ.value == "https://api.groq.com/openai/v1/"
    assert ModelProvider.OPEN_ROUTER.value == "https://openrouter.ai/api/v1/"
    assert (
        ModelProvider.GEMINI.value
        == "https://generativelanguage.googleapis.com/v1beta/openai/"
    )


# --- construction ----------------------------------------------------------

@pytest.mark.parametrize("provider", list(ModelProvider))
def test_uses_provider_key_and_base_url(provider, monkeypatch, fake_openai):
    monkeypatch.setenv(ENV_VARS[provider], "secret")

    LLM(provider)

    fake_openai.assert_called_once_with(api_key="secret", base_url=provider.value)


@pytest.mark.parametrize("provider", list(ModelProvider))
def test_missing_key_raises(provider, fake_openai):
    with pytest.raises(InvalidApiKeyException):
        LLM(provider)

    fake_openai.assert_not_called()


def test_other_providers_key_is_not_used(monkeypatch, fake_openai):
    monkeypatch.setenv("GROQ_API", "key")

    with pytest.raises(InvalidApiKeyException):
        LLM(ModelProvider.GEMINI)


def test_explicit_model_is_used_in_call(monkeypatch, fake_openai, create):
    monkeypatch.setenv("GROQ_API", "key")

    LLM(ModelProvider.GROQ, model="my-model").call("hi")

    assert create.call_args.kwargs["model"] == "my-model"


@pytest.mark.parametrize(
    "provider, expected",
    [
        (ModelProvider.OPEN_ROUTER, "openrouter/free"),
        (ModelProvider.GROQ, "openai/gpt-oss-120b"),
        (ModelProvider.GEMINI, "gemini-4-hydrogen"),
    ],
)
def test_default_model_per_provider(provider, expected, monkeypatch, fake_openai, create):
    monkeypatch.setenv(ENV_VARS[provider], "key")

    LLM(provider).call("hi")

    assert create.call_args.kwargs["model"] == expected


def test_stores_provider(llm):
    assert llm.provider is ModelProvider.GROQ


def test_invalid_provider_raises(fake_openai):
    with pytest.raises(ValueError):
        LLM("groq")  # type: ignore[arg-type]

    fake_openai.assert_not_called()


# --- before any call -------------------------------------------------------

@pytest.mark.parametrize(
    "getter",
    [
        "get_response",
        "get_tokens",
        "get_finish_reason",
        "get_final_answer",
        "get_prompt",
        "get_prev_prompt",
    ],
)
def test_getters_raise_before_call(llm, getter):
    with pytest.raises(NoPreviousCallException):
        getattr(llm, getter)()


# --- call ------------------------------------------------------------------

def test_call_sends_model_and_messages(llm, create):
    llm.call("hello")

    create.assert_called_once_with(
        model="test-model",
        messages=[
            {"role": "system", "content": ModelConfig().system_prompt},
            {"role": "user", "content": "hello"},
        ],
    )


def test_getters_after_call(llm):
    llm.call("hello")

    assert llm.get_prompt() == "hello"
    assert llm.get_response() == "hi"
    assert llm.get_tokens() == 42
    assert llm.get_finish_reason() == "stop"


def test_response_none_content_returns_empty_string(llm, create):
    create.return_value = make_response(content=None)

    llm.call("hello")

    assert llm.get_response() == ""


def test_tokens_none_when_usage_missing(llm, create):
    response = make_response()
    response.usage = None
    create.return_value = response

    llm.call("hello")

    assert llm.get_tokens() is None


def test_finish_reason_length(llm, create):
    create.return_value = make_response(finish_reason="length")

    llm.call("hello")

    assert llm.get_finish_reason() == "length"


# --- get_final_answer ------------------------------------------------------

def test_final_answer_on_stop(llm, create):
    create.return_value = make_response(content="answer", finish_reason="stop")

    llm.call("hello")

    assert llm.get_final_answer() == "answer"


@pytest.mark.parametrize("reason", ["length", "content_filter", "tool_calls"])
def test_final_answer_none_when_not_stopped(llm, create, reason):
    create.return_value = make_response(finish_reason=reason)

    llm.call("hello")

    assert llm.get_final_answer() is None


def test_final_answer_empty_string_when_content_none(llm, create):
    create.return_value = make_response(content=None, finish_reason="stop")

    llm.call("hello")

    assert llm.get_final_answer() == ""


# --- prompt history --------------------------------------------------------

def test_prev_prompt_raises_after_single_call(llm):
    llm.call("first")

    assert llm.get_prompt() == "first"
    with pytest.raises(NoPreviousCallException):
        llm.get_prev_prompt()


def test_prev_prompt_tracks_previous_call(llm):
    llm.call("first")
    llm.call("second")
    llm.call("third")

    assert llm.get_prompt() == "third"
    assert llm.get_prev_prompt() == "second"


def test_second_call_overwrites_state(llm, create):
    llm.call("first")
    create.return_value = make_response(
        content="second answer", finish_reason="length", total_tokens=7
    )

    llm.call("second")

    assert llm.get_prompt() == "second"
    assert llm.get_prev_prompt() == "first"
    assert llm.get_response() == "second answer"
    assert llm.get_tokens() == 7
    assert llm.get_finish_reason() == "length"


def test_call_error_propagates_and_leaves_state_empty(llm, create):
    create.side_effect = RuntimeError("boom")

    with pytest.raises(RuntimeError):
        llm.call("hello")

    for getter in ("get_prompt", "get_prev_prompt", "get_response"):
        with pytest.raises(NoPreviousCallException):
            getattr(llm, getter)()


def test_failed_call_keeps_previous_state(llm, create):
    llm.call("first")
    create.side_effect = RuntimeError("boom")

    with pytest.raises(RuntimeError):
        llm.call("second")

    assert llm.get_prompt() == "first"
    assert llm.get_response() == "hi"
    with pytest.raises(NoPreviousCallException):
        llm.get_prev_prompt()


# --- conversation history --------------------------------------------------

def test_history_is_sent_on_later_calls(llm, create):
    create.side_effect = [
        make_response(content="a1"),
        make_response(content="a2"),
        make_response(content="a3"),
    ]

    llm.call("q1")
    llm.call("q2")
    llm.call("q3")

    # the same list object is passed each time, so check the final state
    assert create.call_count == 3
    assert create.call_args.kwargs["messages"] == [
        {"role": "system", "content": ModelConfig().system_prompt},
        {"role": "user", "content": "q1"},
        {"role": "assistant", "content": "a1"},
        {"role": "user", "content": "q2"},
        {"role": "assistant", "content": "a2"},
        {"role": "user", "content": "q3"},
    ]


def test_system_prompt_sent_only_once(llm, create):
    llm.call("q1")
    llm.call("q2")

    messages = create.call_args.kwargs["messages"]
    assert [m["role"] for m in messages].count("system") == 1


def test_none_content_is_stored_as_empty_assistant_message(llm, create):
    create.side_effect = [make_response(content=None), make_response()]

    llm.call("q1")
    llm.call("q2")

    assert create.call_args.kwargs["messages"][2] == {
        "role": "assistant",
        "content": "",
    }
