#!/usr/bin/env python3
"""CLI tool for delegating coding tasks to a self-hosted Unsloth/Qwen server."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qwen_client


def _mask_key(key: str) -> str:
    if not key or key == "CHANGE_ME":
        return "<not set>"
    if len(key) <= 8:
        return "****"
    return f"{key[:4]}...{key[-4:]}"


def _read_files_context(file_paths: list[str]) -> str:
    chunks: list[str] = []
    for raw_path in file_paths:
        p = Path(raw_path).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"File not found: {raw_path}")
        content = p.read_text(encoding="utf-8", errors="replace")
        chunks.append(f"### File: {raw_path}\n```\n{content}\n```")
    return "\n\n".join(chunks)


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="qwen-worker",
        description="Delegate coding tasks to your self-hosted Unsloth/Qwen endpoint.",
    )
    parser.add_argument("prompt", nargs="*", help="Prompt text, or subcommand: models | config | ping")
    parser.add_argument("-f", "--file", action="append", default=[], help="Attach file(s) as context")
    parser.add_argument("-m", "--model", help="Override QWEN_MODEL")
    parser.add_argument("-s", "--system", default="You are a concise, expert software engineer.", help="System prompt")
    parser.add_argument("-t", "--temperature", type=float, help="Sampling temperature")
    parser.add_argument("--max-tokens", type=int, help="Max output tokens")
    parser.add_argument("--json", action="store_true", help="Print raw JSON response")

    args = parser.parse_args()
    cfg = qwen_client.load_config()

    # Subcommands
    if len(args.prompt) == 1 and args.prompt[0] in ("models", "ping"):
        try:
            data = qwen_client.list_models(cfg)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            models = [m.get("id", "<unknown>") for m in data.get("data", [])]
            print(f"Connected to {cfg.get('QWEN_BASE_URL')} ({len(models)} model(s)):")
            for m in models:
                print(f"  - {m}")
        return 0

    if len(args.prompt) == 1 and args.prompt[0] == "config":
        print(f"Config file : {qwen_client.DEFAULT_CONFIG_PATH}")
        print(f"Base URL    : {cfg.get('QWEN_BASE_URL', '')}")
        print(f"API Key     : {_mask_key(cfg.get('QWEN_API_KEY', ''))}")
        print(f"Model       : {cfg.get('QWEN_MODEL', '')}")
        print(f"Timeout     : {cfg.get('QWEN_TIMEOUT', '')}s")
        return 0

    prompt_text = " ".join(args.prompt).strip()
    stdin_text = ""
    if not sys.stdin.isatty():
        stdin_text = sys.stdin.read().strip()

    if not prompt_text and not stdin_text:
        parser.print_help()
        return 1

    parts: list[str] = []
    if args.file:
        try:
            parts.append(_read_files_context(args.file))
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
    if stdin_text:
        parts.append(f"### Stdin:\n```\n{stdin_text}\n```")
    if prompt_text:
        parts.append(prompt_text)

    messages = [
        {"role": "system", "content": args.system},
        {"role": "user", "content": "\n\n".join(parts)},
    ]

    try:
        resp = qwen_client.chat_completion(
            messages,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            cfg=cfg,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(resp, indent=2))
    else:
        print(qwen_client.extract_text(resp))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
