# How to run the Magnitude API test

Everything is already set up on this machine:

- `magnitude` CLI is on PATH (`~/.magnitude/bin/magnitude`)
- Model is loaded and **Ready**: `hf:unsloth/Qwen3.5-9B-GGUF/Qwen3.5-9B-Q3_K_S.gguf`
- Context is already set to **16K** (of 256K)

So skip steps 0 and 1 in `docs/7.md` and run the test directly.

## 1. Run the streaming chat completion test

```bash
M="hf:unsloth/Qwen3.5-9B-GGUF/Qwen3.5-9B-Q3_K_S.gguf"

curl -sS -N -m 120 http://localhost:10100/inference/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$M\",\"messages\":[{\"role\":\"user\",\"content\":\"hello\"}],\"max_tokens\":16,\"stream\":true,\"reasoning_effort\":\"none\"}"
```

Expected: streamed JSON chunks, then a final chunk containing `timings`
(`time_to_first_token_ms`, `predicted_per_second`).

On this 4-core CPU box expect roughly:
- first token ~1–2 s
- generation ~2–3 tok/s
- total ~5 s

## 2. Watch model status (optional, separate terminal)

```bash
magnitude models list
```

STATUS should stay `Ready`.

## 3. If you open a new terminal and `magnitude` is not found

```bash
export PATH="$HOME/.magnitude/bin:$PATH"
```

## 4. If something goes wrong

| Symptom | Check |
|---|---|
| `magnitude: command not found` | Run the `export PATH=...` line above |
| `curl: (28) Operation timed out` | Ensure context is 16K (`magnitude models context "$M" 16k`) and `"stream":true` is present |
| `model not found` | Copy the exact model ID from `magnitude models list` |
| `401 Unauthorized` | Only happens if keys/remote access are enabled; localhost needs no key |
| Very slow | Normal for CPU-only (~3 tok/s); keep context 8K–16K and prompts short |

## 5. Re-set context or reload the model (only if needed)

```bash
M="hf:unsloth/Qwen3.5-9B-GGUF/Qwen3.5-9B-Q3_K_S.gguf"
magnitude models context "$M" 16k
magnitude models load "$M"
magnitude models list   # wait until STATUS is Ready
```
