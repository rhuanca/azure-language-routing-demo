# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Goal

Minimal CLI chat app to test Azure AI Language routing (CLU and CQA) in isolation. The focus is on understanding how the Language service decides which path to take — not on building a full application.

## Architecture

```
User input (CLI)
    │
    ▼
Azure AI Language Service
    ├── CLU → intent + entities extracted → mock handler (hardcoded response)
    ├── CQA → exact Q&A match → return answer directly
    └── No match / low confidence → mock fallback (hardcoded response)
```

- **No web server, no frontend, no FastAPI** — just a Python CLI loop (`input()` / `print()`)
- **No LLM calls** — the point is to test Language service routing, not GPT
- **Mock handlers** — each route (order status, cancellation, refund, etc.) is a simple function returning a hardcoded string. No real business logic.
- **Single file preferred** — keep it simple, one `main.py` unless complexity demands splitting

## Azure Services Required

Only **Azure AI Language** (CLU + CQA):

| Variable | Purpose |
|---|---|
| `LANGUAGE_ENDPOINT` | Azure AI Language endpoint URL |
| `LANGUAGE_KEY` | Azure AI Language API key (if not using Managed Identity) |
| `CLU_PROJECT_NAME` | CLU project name (e.g. `conv-assistant-clu`) |
| `CLU_DEPLOYMENT_NAME` | CLU deployment name (e.g. `clu-m1-d1`) |
| `CLU_CONFIDENCE_THRESHOLD` | Minimum confidence to accept CLU result (default `0.5`) |
| `CQA_PROJECT_NAME` | CQA project name (e.g. `conv-assistant-cqa`) |
| `CQA_DEPLOYMENT_NAME` | CQA deployment name (default `production`) |
| `CQA_CONFIDENCE_THRESHOLD` | Minimum confidence to accept CQA result (default `0.5`) |

## Run

```bash
uv sync
uv run main.py
```

## Routing Logic

1. Send user input to **CQA** — if confidence above threshold, return the answer (FAQ path).
2. Send user input to **CLU** — if confidence above threshold, extract intent + entities, dispatch to mock handler.
3. If neither matches — print fallback message.

The decision flow and confidence scores should be printed to stdout so the user can see why a particular path was chosen.

## Mock Handlers

Each CLU intent maps to a mock function. Example intents from the accelerator's sample data:

- `OrderStatus` → `"[MOCK] Order #<id> is currently being shipped."`
- `OrderCancellation` → `"[MOCK] Order #<id> has been cancelled."`
- `OrderRefund` → `"[MOCK] Refund for order #<id> has been initiated."`
- Unknown intent → `"[MOCK] I don't know how to handle intent: <intent>"`

## Output Format

For every user message, print the routing decision:

```
You: What is your return policy?
[ROUTE] CQA (confidence: 0.92)
Bot: Our return policy allows returns within 30 days...

You: What is the status of order 12?
[ROUTE] CLU → intent=OrderStatus, entities=[{order_id: 12}] (confidence: 0.87)
Bot: [MOCK] Order #12 is currently being shipped.

You: Tell me a joke
[ROUTE] Fallback (CQA confidence: 0.12, CLU confidence: 0.15)
Bot: [MOCK] I can only help with orders and FAQs.
```

## Package Manager

This project uses **uv** for dependency management. Dependencies are declared in `pyproject.toml`.

```
azure-ai-language-conversations
azure-ai-language-questionanswering
azure-identity
```
