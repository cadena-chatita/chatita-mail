"""Prompts built from email text must reach AION Brain with no tools allowed (offline)."""
import asyncio

from backend.ai import aion_client
from backend.ai.aion_client import AIONBrainClient


class _Response:
    def raise_for_status(self):
        return None

    def json(self):
        return {"output": "ok"}


def _capture_http(monkeypatch):
    sent = {}

    class _Client:
        def __init__(self, **_kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_exc):
            return False

        async def post(self, _url, json, headers):
            sent.update(json)
            return _Response()

    monkeypatch.setattr(aion_client.httpx, "AsyncClient", _Client)
    return sent


def test_http_allows_no_tools_by_default(monkeypatch):
    sent = _capture_http(monkeypatch)
    out = asyncio.run(AIONBrainClient(mode="http", allow_fallback=False).orchestrate("From: someone", "simple"))
    assert out["ok"] is True
    assert sent["toolScope"] == []


def test_http_passes_an_explicit_scope(monkeypatch):
    sent = _capture_http(monkeypatch)
    client = AIONBrainClient(mode="http", allow_fallback=False)
    asyncio.run(client.orchestrate("q", "simple", tool_scope=["chatita_calendar"]))
    assert sent["toolScope"] == ["chatita_calendar"]


def test_stdio_allows_no_tools_by_default(monkeypatch):
    sent = {}

    async def _call(self, tool, arguments):
        sent.update(arguments)
        return {"output": "ok"}

    monkeypatch.setattr(AIONBrainClient, "_call_mcp_tool", _call)
    asyncio.run(AIONBrainClient(mode="stdio", allow_fallback=False).orchestrate("q", "simple", priority="P2"))
    assert sent == {"query": "q", "taskType": "simple", "toolScope": [], "priority": "P2"}
