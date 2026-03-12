# Contract: Brain Interface

**Module**: `phase-4-platinum/orchestrator/brain.py`
**Date**: 2026-03-11

---

## Public Interface

### `Brain.ask(prompt, system="", max_tokens=1024) -> str`

**Description**: Send a prompt to the configured LLM provider and return the response text.

**Inputs**:
| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `prompt` | str | yes | — | User/task message |
| `system` | str | no | `""` | System instruction; empty string → provider default |
| `max_tokens` | int | no | `1024` | Max response tokens |

**Outputs**:
| Type | Description |
|------|-------------|
| `str` | Response text from LLM |

**Errors**:
| Exception | Condition |
|-----------|-----------|
| `ConfigurationError` | `LLM_PROVIDER` missing or invalid on Brain init |
| `ProviderError` | API call failed (wraps provider SDK exception); message includes provider name |
| `TimeoutError` | API call exceeded 30s timeout |

---

### `Brain.__init__(provider=None)`

**Description**: Instantiate Brain; loads provider from `LLM_PROVIDER` env var if `provider` is None.

**Inputs**:
| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `provider` | str \| None | no | `None` | Override env var (useful for tests) |

**Errors**:
| Exception | Condition |
|-----------|-----------|
| `ConfigurationError` | `LLM_PROVIDER` not in `{anthropic, groq, openrouter}` |

---

## Environment Variables Consumed

| Variable | Required For | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | All | `anthropic` (with warning) |
| `ANTHROPIC_API_KEY` | `anthropic` | — |
| `ANTHROPIC_MODEL` | `anthropic` | `claude-sonnet-4-6` |
| `GROQ_API_KEY` | `groq` | — |
| `GROQ_MODEL` | `groq` | `llama3-8b-8192` |
| `OPENROUTER_API_KEY` | `openrouter` | — |
| `OPENROUTER_MODEL` | `openrouter` | `meta-llama/llama-3-70b` |

---

## Contract: BaseProvider (abstract)

**Module**: `phase-4-platinum/orchestrator/providers/base_provider.py`

```
BaseProvider.complete(prompt: str, system: str, max_tokens: int) -> str
```

All provider classes MUST implement this method.
