# Query Pathway A/B Baseline (2026-12-20)

Host: `optiplex3060` (CPU/Ollama), pod: `cells.pod.sqlite3`, question: `"how do I structure bash install scripts"`.

| Model | Seconds | Measured Joules | Grounding Observation |
|---|---:|---:|---|
| `qwen2.5:3b` | 47.3 | 1708 | Ignored retrieved cells; returned generic bash advice. |
| `qwen3.5:9b` | 252.1 | 8675 | Attempted context-only grounding (Claude Flow / `.claude/help`), emitted `<think>` markup, ~5.1x energy cost. |

## Takeaways
- **Pods reduce ungrounded drift only when paired with a model that obeys context constraints** and clean retrieval (noisy cells still consume reasoning budget).
- **Hash chains prove receipt integrity, not model truth**—enabling low-power edge nodes (e.g., Galaxy A15) to verify linkage without rerunning inference.
