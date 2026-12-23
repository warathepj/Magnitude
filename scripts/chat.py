#!/usr/bin/env python3
"""Minimal terminal chat UI for a local Magnitude server (stdlib only)."""

import json
import os
import sys
import time
import urllib.error
import urllib.request

try:
    import readline  # noqa: F401  # enables arrow-key input history
except ImportError:
    pass

BASE_URL = os.environ.get("MAGNITUDE_URL", "http://localhost:10100/inference/v1").rstrip("/")
DEFAULT_MODEL = "hf:unsloth/Qwen3.5-9B-GGUF/Qwen3.5-9B-Q3_K_S.gguf"
MODEL = os.environ.get("MAGNITUDE_MODEL", DEFAULT_MODEL)
MAX_TOKENS = int(os.environ.get("MAGNITUDE_MAX_TOKENS", "512"))
REQUEST_TIMEOUT = 300

HELP = """Commands:
  /help            show this help
  /clear           reset conversation history
  /model [id]      show or set the model ID
  /context         show message count and size
  /quit, /exit     leave the chat
Ctrl+C cancels the current reply; press it again at the prompt to exit."""


def chat_url() -> str:
    return f"{BASE_URL}/chat/completions"


def stream_reply(messages: list) -> str:
    """Send the conversation and print streamed reply tokens. Returns full text."""
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "stream": True,
        "reasoning_effort": "none",
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        chat_url(),
        data=data,
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
        method="POST",
    )

    parts = []
    timings = None
    started = time.monotonic()

    def handle(payload_text: str) -> bool:
        """Process one SSE payload. Returns True when the stream is done."""
        nonlocal timings
        if payload_text.strip() == "[DONE]":
            return True
        try:
            obj = json.loads(payload_text)
        except json.JSONDecodeError:
            return False
        if isinstance(obj.get("timings"), dict):
            timings = obj["timings"]
        choices = obj.get("choices") or []
        if choices:
            delta = choices[0].get("delta") or {}
            piece = delta.get("content")
            if piece:
                parts.append(piece)
                sys.stdout.write(piece)
                sys.stdout.flush()
        return False

    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        buffer = []
        done = False
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            if line.startswith("data:"):
                buffer.append(line[5:].lstrip())
                continue
            if line != "" and not line.startswith(":"):
                # Ignore SSE fields like event:/id: lines.
                continue
            if not buffer:
                continue
            done = handle("\n".join(buffer))
            buffer = []
            if done:
                break
        if not done and buffer:
            handle("\n".join(buffer))

        sys.stdout.write("\n")
        sys.stdout.flush()

    elapsed = time.monotonic() - started
    text = "".join(parts)
    rate = extract_rate(timings, text, elapsed)
    if rate is not None:
        print(f"[{rate:.1f} tok/s]")
    return text


def extract_rate(timings, text: str, elapsed: float):
    if isinstance(timings, dict):
        for key in ("predicted_per_second", "tokens_per_second", "tok_per_s"):
            value = timings.get(key)
            if isinstance(value, (int, float)) and value > 0:
                return float(value)
        predicted = timings.get("predicted_n") or timings.get("output_tokens")
        total_ms = timings.get("total_ms")
        if isinstance(predicted, (int, float)) and isinstance(total_ms, (int, float)) and total_ms > 0:
            return predicted / (total_ms / 1000.0)
    est_tokens = max(1, len(text) // 4)
    if elapsed > 0 and text:
        return est_tokens / elapsed
    return None


def warn(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)


def main() -> int:
    global MODEL
    messages: list = []
    print(f"Model: {MODEL}")
    print(f"Server: {BASE_URL}")
    print("Type /help for commands.\n")

    while True:
        try:
            prompt = "\nYou> "
            user = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return 0

        if not user:
            continue

        if user.startswith("/"):
            cmd, _, arg = user.partition(" ")
            cmd = cmd.lower()
            arg = arg.strip()
            if cmd in ("/quit", "/exit"):
                print("Bye.")
                return 0
            if cmd == "/help":
                print(HELP)
                continue
            if cmd == "/clear":
                messages.clear()
                print("History cleared.")
                continue
            if cmd == "/model":
                if arg:
                    MODEL = arg
                    print(f"Model set to: {MODEL}")
                else:
                    print(MODEL)
                continue
            if cmd == "/context":
                chars = sum(len(m.get("content") or "") for m in messages)
                print(f"{len(messages)} messages, ~{chars} chars")
                continue
            print(f"Unknown command: {cmd} (try /help)")
            continue

        messages.append({"role": "user", "content": user})
        print("\nAssistant> ", end="", flush=True)
        try:
            reply = stream_reply(messages)
        except KeyboardInterrupt:
            print("\n[cancelled]")
            messages.pop()  # drop the unanswered user message
            continue
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="replace").strip()
            except Exception:
                pass
            print()
            warn(f"HTTP {exc.code} {exc.reason}" + (f": {body}" if body else ""))
            messages.pop()
            if exc.code == 404:
                print("Hint: check the model ID with 'magnitude models list' or /model <id>.")
            continue
        except urllib.error.URLError as exc:
            print()
            warn(f"cannot reach {BASE_URL} ({exc.reason})")
            print("Is Magnitude running and the model loaded? Try: magnitude models list")
            messages.pop()
            continue
        except (TimeoutError, OSError) as exc:
            print()
            warn(str(exc) or "connection timed out")
            messages.pop()
            continue

        messages.append({"role": "assistant", "content": reply})
        print()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nBye.")
        sys.exit(0)
