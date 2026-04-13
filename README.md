# Azure AI Language Routing PoC

Minimal CLI chat app that tests how Azure AI Language routes user input through different services — without any LLM, web server, or real business logic.

The goal is to understand **how the Language service decides which path to take**: FAQ lookup (CQA) vs intent classification (CLU), using Azure's built-in Orchestration Workflow to make that decision server-side in a single API call.

## Architecture

```mermaid
flowchart TD
    A["User input (CLI)"] --> B["Orchestration Workflow\n(single API call)"]
    B --> C{"Azure decides\nroute"}
    C -->|"FAQ-like question"| D["CQA\n(Custom Question Answering)"]
    C -->|"Action request"| E["CLU\n(Conversational Language Understanding)"]
    C -->|"Low confidence"| F["Fallback"]
    D --> G["Return stored answer"]
    E --> H["Extract intent + entities"]
    H --> I["Mock handler\n(hardcoded response)"]
    F --> J["'I can only help with\norders and FAQs.'"]

    style B fill:#4a90d9,color:#fff
    style D fill:#50b86c,color:#fff
    style E fill:#e8a838,color:#fff
    style F fill:#d94a4a,color:#fff
```

### What each service does

| Service | Type | Purpose |
|---|---|---|
| **CQA** (Custom Question Answering) | Fuzzy text lookup | Matches user questions to stored Q&A pairs. No training needed — import data, deploy, query. Similar to a database with fuzzy search. |
| **CLU** (Conversational Language Understanding) | Trained ML model | Classifies user intent (e.g. OrderStatus, OrderCancellation) and extracts entities (e.g. OrderId). Requires training on sample utterances before deployment. |
| **Orchestration Workflow** | Router | Sits in front of CQA and CLU. Azure decides which service to call based on the user's input, in a single API call. Also a trained model. |

### How routing works

Without Orchestration, you'd need to call CQA and CLU separately and decide client-side which result to trust:

```
Client calls CQA → checks confidence → if low, calls CLU → checks confidence → fallback
```

With Orchestration, Azure handles this server-side:

```
Client calls Orchestration → Azure picks CQA or CLU → returns the result
```

## Pros and Cons

### Pros

- **No LLM required** — routing is handled by lightweight, purpose-built Language models, not GPT. Lower cost, lower latency, deterministic behavior.
- **Single API call** — the Orchestration Workflow routes to the right service server-side, simplifying client code.
- **Structured extraction** — CLU returns typed intents and entities, not free-form text. Easy to map to business logic.
- **Confidence scores** — every response includes a confidence score, making it easy to set thresholds and decide when to fall back.
- **Low cost** — Azure AI Language pricing is significantly cheaper than LLM inference.

### Cons

- **Rigid intents** — CLU intents must be predefined and trained. Adding a new intent requires re-training and re-deploying the model.
- **Limited understanding** — CLU classifies into fixed categories. It can't handle open-ended conversations or reasoning like an LLM can.
- **Training data required** — CLU and Orchestration need sample utterances to train on. Quality depends on the breadth of your examples.
- **No generative responses** — CQA returns exact stored answers, CLU returns intents. Neither can compose a natural language response to novel questions.
- **Personal accounts not supported in Language Studio** — the GUI for managing CLU/CQA projects requires a work/school Microsoft account. Workaround: use the SDK/REST API programmatically (which is what this project does).

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- An Azure AI Language resource (with Custom Question Answering enabled)

## Setup

1. Clone and install dependencies:

```bash
uv sync
```

2. Copy `.env.example` to `.env` and fill in your Azure credentials:

```bash
cp .env.example .env
```

Get `LANGUAGE_ENDPOINT` and `LANGUAGE_KEY` from the Azure Portal → your Language resource → Keys and Endpoint.

3. Provision the Language projects (CQA, CLU, Orchestration):

```bash
uv run setup_cqa.py            # Creates CQA project, imports Q&A pairs, deploys
uv run setup_clu.py            # Creates CLU project, imports utterances, trains, deploys
uv run setup_orchestration.py  # Creates Orchestration project, links CQA+CLU, trains, deploys
```

CLU and Orchestration training may take a few minutes each.

4. Run the app:

```bash
uv run main.py
```

## Example Session

```
You: What is your return policy?
[ROUTE] CQA (confidence: 0.92)
Bot: Our return policy allows returns within 30 days of purchase...

You: What is the status of order 12345?
[ROUTE] CLU → intent=OrderStatus, entities=[OrderId: 12345] (confidence: 0.87)
Bot: [MOCK] Order #12345 is currently being shipped.

You: Cancel order 99999
[ROUTE] CLU → intent=OrderCancellation, entities=[OrderId: 99999] (confidence: 0.91)
Bot: [MOCK] Order #99999 has been cancelled.

You: Tell me a joke
[ROUTE] Fallback (confidence: 0.15)
Bot: [MOCK] I can only help with orders and FAQs.
```

## Utility Scripts

| Script | Purpose |
|---|---|
| `setup_cqa.py` | Create and deploy the CQA project with sample Q&A pairs |
| `setup_clu.py` | Create, train, and deploy the CLU project with sample intents/utterances |
| `setup_orchestration.py` | Create, train, and deploy the Orchestration project linking CQA + CLU |
| `list_cqa.py` | List all Q&A pairs in the CQA project |
