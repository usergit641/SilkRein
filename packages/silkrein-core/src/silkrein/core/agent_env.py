"""Which coding agent launched this MCP server, and the model it has selected.

The server is started by a coding agent — Claude Code, OpenCode or Pi. Each
leaves process markers its children inherit and names itself in the MCP
``initialize`` handshake (``clientInfo.name``: ``claude-code``, ``opencode``,
``pi``). The model selected in the session is visible only where the agent
exports it: Pi puts ``PI_MODEL`` and ``PI_PROVIDER`` into its tools'
environment; OpenCode exports no selected model to child processes, so its
launcher must set ``SILKREIN_AGENT_MODEL`` explicitly. The server's own calls
use an ``anthropic.Anthropic()`` client, so a detected model is used only when
its provider is ``anthropic``; otherwise the caller's fallback stands.
Nothing is guessed: an unknown agent or model is ``None``.
"""
from __future__ import annotations

import os
from collections.abc import Mapping

CLAUDE_CODE = "claude-code"
OPENCODE = "opencode"
PI = "pi"

#: ``AI_AGENT`` values the clients set, mapped to the name reported here.
_AI_AGENT = {"claude": CLAUDE_CODE, "claude-code": CLAUDE_CODE,
             "claudecode": CLAUDE_CODE, "opencode": OPENCODE, "pi": PI}
#: MCP ``clientInfo.name`` values the clients send at ``initialize``.
_CLIENT_NAME = {"claude-code": CLAUDE_CODE, "claude_code": CLAUDE_CODE,
                "claude": CLAUDE_CODE, "opencode": OPENCODE,
                "pi": PI, "pi-coding-agent": PI}
#: Markers a client sets on/off (``"1"``, ``"true"``); a false value is ignored.
_FLAG_MARKERS = (("OPENCODE", OPENCODE), ("PI_CODING_AGENT", PI),
                 ("CLAUDECODE", CLAUDE_CODE))
#: Session-id markers a client exports into every child process.
_SESSION_MARKERS = (("OPENCODE_SESSION_ID", OPENCODE), ("PI_SESSION_ID", PI),
                    ("CLAUDE_CODE_SESSION_ID", CLAUDE_CODE))


def _on(value: object) -> bool:
    return str(value or "").strip().lower() not in ("", "0", "false", "no", "off")


def from_environ(environ: Mapping[str, str] | None = None) -> dict:
    """``{name, source}`` of the agent from process markers alone."""
    env = os.environ if environ is None else environ
    ai = str(env.get("AI_AGENT", "")).strip().lower()
    if ai in _AI_AGENT:
        return {"name": _AI_AGENT[ai], "source": "env:AI_AGENT"}
    # Claude Code also exports its version in the value, e.g.
    # ``claude-code_2-1-358_agent`` (#1366).
    if ai.startswith("claude-code_"):
        return {"name": CLAUDE_CODE, "source": "env:AI_AGENT"}
    for var, name in _FLAG_MARKERS:
        if _on(env.get(var)):
            return {"name": name, "source": f"env:{var}"}
    for var, name in _SESSION_MARKERS:
        if str(env.get(var, "")).strip():
            return {"name": name, "source": f"env:{var}"}
    return {"name": None, "source": None}


def from_client(client: Mapping[str, str] | None) -> dict:
    """``{name, source}`` of the agent from the MCP ``clientInfo``."""
    raw = str((client or {}).get("name") or "").strip()
    name = _CLIENT_NAME.get(raw.lower())
    return {"name": name, "source": f"clientInfo:{raw}" if name else None}


def selected_model(agent: str | None,
                   environ: Mapping[str, str] | None = None) -> dict:
    """``{model, provider, source}`` of the session's model, when visible."""
    env = os.environ if environ is None else environ
    model = str(env.get("SILKREIN_AGENT_MODEL", "")).strip()
    if model:
        provider = str(env.get("SILKREIN_AGENT_PROVIDER", "")).strip() or None
        return {"model": model, "provider": provider,
                "source": "env:SILKREIN_AGENT_MODEL"}
    if agent == PI:
        model = str(env.get("PI_MODEL", "")).strip()
        if model:
            provider = str(env.get("PI_PROVIDER", "")).strip() or None
            return {"model": model, "provider": provider, "source": "env:PI_MODEL"}
    return {"model": None, "provider": None, "source": None}


def _is_anthropic(provider: object) -> bool:
    return str(provider or "").strip().lower() == "anthropic"


def default_model(fallback: str,
                  environ: Mapping[str, str] | None = None) -> str:
    """The agent's model when its provider is Anthropic, else ``fallback``.

    The server's own model calls build an ``anthropic.Anthropic()`` client, so a
    model from another provider (e.g. ``deepseek-v4.1-flash`` from
    ``opencode-go``) must not be sent there; it would fail where the built-in
    default works. ``SILKREIN_AGENT_PROVIDER`` / ``PI_PROVIDER`` must name
    ``anthropic`` for the detected model to be used.
    """
    env = os.environ if environ is None else environ
    seen = from_environ(env)
    picked = selected_model(seen["name"], env)
    if picked["model"] and _is_anthropic(picked["provider"]):
        return picked["model"]
    return fallback


def resolve_model(model: str | None, fallback: str, *,
                  env_override: str | None = None,
                  environ: Mapping[str, str] | None = None) -> str:
    """Model id at call time: explicit argument, env override, agent, fallback.

    ``None`` means "not given"; any string passed by the caller, including
    ``fallback`` itself, is returned unchanged.
    """
    if model is not None:
        return model
    env = os.environ if environ is None else environ
    if env_override:
        value = str(env.get(env_override, "") or "").strip()
        if value:
            return value
    return default_model(fallback, env)


def agent_info(client: Mapping[str, str] | None = None,
               environ: Mapping[str, str] | None = None) -> dict:
    """The agent (``clientInfo`` first, then environment) and its model."""
    seen = from_client(client)
    if seen["name"] is None:
        seen = from_environ(environ)
    picked = selected_model(seen["name"], environ)
    shown = ({"name": client.get("name"), "version": client.get("version")}
             if client else None)
    return {
        "name": seen["name"],
        "source": seen["source"],
        "model": picked["model"],
        "provider": picked["provider"],
        "model_source": picked["source"],
        "client": shown,
    }
