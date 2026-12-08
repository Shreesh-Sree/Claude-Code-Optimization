#!/usr/bin/env python3
"""Minimal, zero-dependency MCP stdio server for self-hosted Unsloth/Qwen models."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qwen_client

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "qwen-worker", "version": "1.0.0"}

TOOLS = [
    {
        "name": "qwen_generate",
        "description": (
            "Delegate a coding, refactoring, documentation, or boilerplate generation task to the "
            "self-hosted Unsloth/Qwen model to save Claude quota. Optionally attach local file_paths as context."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Task instructions for Qwen"},
                "file_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional local file paths to read and include as context",
                },
                "system_prompt": {"type": "string", "description": "Optional custom system prompt"},
                "model": {"type": "string", "description": "Optional model override"},
                "max_tokens": {"type": "integer", "description": "Optional max output tokens"},
                "output_path": {
                    "type": "string",
                    "description": "Optional file path to write Qwen's output directly to disk (saves Claude output tokens)",
                },
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "qwen_write_tests",
        "description": "Ask the self-hosted Unsloth/Qwen model to write unit tests for a given source file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the source file to test"},
                "framework": {"type": "string", "description": "Optional test framework (e.g., pytest, cargo test, jest)"},
                "instructions": {"type": "string", "description": "Optional extra instructions or edge cases"},
                "output_path": {
                    "type": "string",
                    "description": "Optional test file path to write directly to disk (saves Claude output tokens)",
                },
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "qwen_review_diff",
        "description": "Ask the self-hosted Unsloth/Qwen model for a fast first-pass review of a code snippet or git diff.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "diff": {"type": "string", "description": "Git diff or code snippet to review"},
                "focus": {"type": "string", "description": "Optional focus area (bugs, performance, security, style)"},
            },
            "required": ["diff"],
        },
    },
    {
        "name": "qwen_list_models",
        "description": "Check connectivity and list all models currently hosted on the Unsloth/Qwen endpoint.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _read_files(paths: list[str]) -> str:
    sections: list[str] = []
    for raw in paths:
        p = Path(raw).expanduser()
        if not p.is_file():
            sections.append(f"### File: {raw}\n[Error: file not found]")
            continue
        sections.append(f"### File: {raw}\n```\n{p.read_text(encoding='utf-8', errors='replace')}\n```")
    return "\n\n".join(sections)


def _strip_code_fences(text: str) -> str:
    lines = text.strip().splitlines()
    if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1]) + "\n"
    return text if text.endswith("\n") else text + "\n"


def _write_output(output_path: str, text: str) -> str:
    clean = _strip_code_fences(text)
    if not clean.strip():
        raise RuntimeError(f"Refusing to write empty output to {output_path}")
    dest = Path(output_path).expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(clean, encoding="utf-8")
    return f"Wrote {len(clean.splitlines())} lines ({len(clean)} bytes) to {dest}"


def _handle_tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "qwen_list_models":
        data = qwen_client.list_models()
        models = [m.get("id", "<unknown>") for m in data.get("data", [])]
        text = "Hosted models:\n" + ("\n".join(f"- {m}" for m in models) if models else "(none reported)")
        return {"content": [{"type": "text", "text": text}]}

    if name == "qwen_generate":
        prompt = args["prompt"]
        file_paths = args.get("file_paths") or []
        output_path = args.get("output_path")
        user_content = f"{_read_files(file_paths)}\n\n{prompt}" if file_paths else prompt
        default_sys = (
            "You are an expert software engineer. Return ONLY raw file contents with no markdown code fences or prose."
            if output_path
            else "You are an expert software engineer. Return clean, accurate code."
        )
        system_prompt = args.get("system_prompt") or default_sys
        resp = qwen_client.chat_completion(
            [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}],
            model=args.get("model"),
            max_tokens=args.get("max_tokens"),
        )
        text = qwen_client.extract_text(resp)
        if output_path:
            return {"content": [{"type": "text", "text": _write_output(output_path, text)}]}
        return {"content": [{"type": "text", "text": text}]}

    if name == "qwen_write_tests":
        file_path = args["file_path"]
        framework = args.get("framework") or "the project's standard test framework"
        extra = args.get("instructions") or ""
        output_path = args.get("output_path")
        context = _read_files([file_path])
        prompt = f"Write thorough unit tests using {framework} for the file above. {extra}".strip()
        sys_prompt = (
            "You are an expert test engineer. Output ONLY raw runnable test file contents with no markdown fences or prose."
            if output_path
            else "You are an expert test engineer. Output complete, runnable tests."
        )
        resp = qwen_client.chat_completion(
            [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"{context}\n\n{prompt}"},
            ]
        )
        text = qwen_client.extract_text(resp)
        if output_path:
            return {"content": [{"type": "text", "text": _write_output(output_path, text)}]}
        return {"content": [{"type": "text", "text": text}]}

    if name == "qwen_review_diff":
        focus = args.get("focus") or "bugs, edge cases, and correctness"
        resp = qwen_client.chat_completion(
            [
                {"role": "system", "content": "You are a senior code reviewer. Be concise and specific."},
                {"role": "user", "content": f"Review the following diff focusing on {focus}:\n\n```diff\n{args['diff']}\n```"},
            ]
        )
        return {"content": [{"type": "text", "text": qwen_client.extract_text(resp)}]}

    raise ValueError(f"Unknown tool: {name}")


def _send(msg: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}

        # Notifications have no id and expect no response
        if req_id is None:
            continue

        try:
            if method == "initialize":
                result: Any = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": SERVER_INFO,
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                tool_name = params.get("name", "")
                tool_args = params.get("arguments") or {}
                try:
                    result = _handle_tool_call(tool_name, tool_args)
                except Exception as exc:
                    result = {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}
            else:
                _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}})
                continue

            _send({"jsonrpc": "2.0", "id": req_id, "result": result})
        except Exception as exc:
            _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}})


if __name__ == "__main__":
    main()
