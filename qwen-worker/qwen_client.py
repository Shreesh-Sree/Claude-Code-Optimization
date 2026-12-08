"""Shared OpenAI-compatible client for self-hosted Unsloth / vLLM / Ollama models."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "qwen-worker" / "config.env"


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, str]:
    """Load config.env values without overriding already-set environment variables."""
    cfg: dict[str, str] = {}
    if config_path.exists():
        for raw_line in config_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            cfg[key] = val

    for key in (
        "QWEN_BASE_URL",
        "QWEN_API_KEY",
        "QWEN_MODEL",
        "QWEN_TIMEOUT",
        "QWEN_TEMPERATURE",
        "QWEN_MAX_TOKENS",
    ):
        if key in os.environ and os.environ[key]:
            cfg[key] = os.environ[key]

    return cfg


def _normalize_v1_url(base_url: str, path: str) -> str:
    base = base_url.rstrip("/")
    if not base.endswith("/v1"):
        base = f"{base}/v1"
    return f"{base}/{path.lstrip('/')}"


def _build_headers(api_key: str) -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "qwen-worker/1.0",
    }
    if api_key and api_key != "CHANGE_ME":
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def list_models(cfg: dict[str, str] | None = None) -> dict[str, Any]:
    """Fetch available models from GET /v1/models."""
    cfg = cfg or load_config()
    base_url = cfg.get("QWEN_BASE_URL", "").strip()
    if not base_url:
        raise RuntimeError("QWEN_BASE_URL is not set in ~/.config/qwen-worker/config.env")

    url = _normalize_v1_url(base_url, "models")
    req = urllib.request.Request(url, headers=_build_headers(cfg.get("QWEN_API_KEY", "")), method="GET")
    timeout = int(cfg.get("QWEN_TIMEOUT", "180"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to connect to {url}: {exc.reason}") from exc


def resolve_model(model: str | None = None, cfg: dict[str, str] | None = None) -> str:
    """Return explicit model or auto-detect the currently served/loaded model from /v1/models."""
    cfg = cfg or load_config()
    chosen = (model or cfg.get("QWEN_MODEL", "")).strip()
    if chosen and chosen.lower() != "auto":
        return chosen
    models_resp = list_models(cfg)
    models = models_resp.get("data") or []
    if not models:
        raise RuntimeError("No models returned by /v1/models; set QWEN_MODEL explicitly or check server.")
    for m in models:
        if m.get("id") and (m.get("loaded") is True or (m.get("status") or {}).get("value") == "loaded"):
            return str(m["id"])
    if not models[0].get("id"):
        raise RuntimeError("No valid model id returned by /v1/models; set QWEN_MODEL explicitly.")
    return str(models[0]["id"])


def chat_completion(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    cfg: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Send a chat completion request to POST /v1/chat/completions."""
    cfg = cfg or load_config()
    base_url = cfg.get("QWEN_BASE_URL", "").strip()
    if not base_url:
        raise RuntimeError("QWEN_BASE_URL is not set in ~/.config/qwen-worker/config.env")

    chosen_model = resolve_model(model, cfg)

    payload: dict[str, Any] = {
        "model": chosen_model,
        "messages": messages,
        "temperature": temperature if temperature is not None else float(cfg.get("QWEN_TEMPERATURE", "0.2")),
        "max_tokens": max_tokens if max_tokens is not None else int(cfg.get("QWEN_MAX_TOKENS", "16384")),
    }

    url = _normalize_v1_url(base_url, "chat/completions")
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers=_build_headers(cfg.get("QWEN_API_KEY", "")),
        method="POST",
    )
    timeout = int(cfg.get("QWEN_TIMEOUT", "180"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to connect to {url}: {exc.reason}") from exc


def extract_text(response: dict[str, Any]) -> str:
    """Extract assistant text from an OpenAI chat completion response, handling reasoning models."""
    choices = response.get("choices") or []
    if not choices:
        raise RuntimeError(f"Qwen returned no choices: {json.dumps(response)[:500]}")
    choice = choices[0]
    msg = choice.get("message") or {}
    finish_reason = choice.get("finish_reason")
    content = (msg.get("content") or "").strip()

    # Strip inline <think>...</think> blocks when final answer follows
    if "</think>" in content:
        after_think = content.split("</think>", 1)[1].strip()
        if after_think:
            return after_think

    if content:
        return content

    reasoning = (msg.get("reasoning_content") or msg.get("reasoning") or "").strip()
    if finish_reason == "length":
        raise RuntimeError(
            "Qwen exhausted max_tokens during reasoning before emitting content (finish_reason=length). "
            "Increase max_tokens or split the task into a smaller prompt."
        )
    if reasoning:
        return reasoning
    raise RuntimeError(f"Qwen returned empty content (finish_reason={finish_reason!r}).")
