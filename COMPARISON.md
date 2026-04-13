# Comparing the Three Approaches

This project implements the same Azure AI Language routing logic in three different ways, each adding a layer of abstraction. All three call the same Orchestration Workflow API under the hood.

## Architecture Comparison

```mermaid
flowchart LR
    subgraph "main.py — Direct API"
        A1["User input"] --> B1["ConversationAnalysisClient"]
        B1 --> C1["if/elif routing logic"]
        C1 --> D1["Hardcoded response"]
    end
```

```mermaid
flowchart LR
    subgraph "main_sk.py — Semantic Kernel"
        A2["User input"] --> B2["ChatCompletionAgent\n(LLM)"]
        B2 -->|"calls"| C2["@kernel_function\nplugin"]
        C2 --> D2["Orchestration API"]
        D2 --> C2
        C2 --> B2
        B2 --> E2["LLM-composed\nresponse"]
    end
```

```mermaid
flowchart LR
    subgraph "main_agent_framework.py — Agent Framework"
        A3["User input"] --> B3["Agent\n(LLM)"]
        B3 -->|"calls"| C3["tool function"]
        C3 --> D3["Orchestration API"]
        D3 --> C3
        C3 --> B3
        B3 --> E3["LLM-composed\nresponse"]
    end
```

## Side-by-Side Code Comparison

### How tools are defined

**Semantic Kernel** — class with `@kernel_function` decorator:

```python
class LanguageOrchestrationPlugin:
    @kernel_function(name="route_query", description="...")
    def route_query(self, query: Annotated[str, "The user's question"]) -> str:
        # call Orchestration API
        return json.dumps(result)
```

**Agent Framework** — plain function with typed parameters:

```python
def route_query(
    query: Annotated[str, Field(description="The user's question")],
) -> str:
    """Route a user query through Azure AI Language."""
    # call Orchestration API
    return json.dumps(result)
```

### How agents are created

**Semantic Kernel** — Kernel + service + plugin + agent:

```python
kernel = Kernel()
kernel.add_service(AzureChatCompletion(...))
kernel.add_plugin(LanguageOrchestrationPlugin(client), plugin_name="language")

agent = ChatCompletionAgent(kernel=kernel, instructions=SYSTEM_PROMPT, name="SupportAgent")
```

**Agent Framework** — single constructor:

```python
agent = Agent(
    client=AzureOpenAIChatClient(...),
    instructions=SYSTEM_PROMPT,
    tools=[route_query],
)
```

### How agents are invoked

**Semantic Kernel** — manages chat history explicitly:

```python
history = ChatHistory()
history.add_user_message(user_input)
async for message in agent.invoke(history):
    response = message.content
history.add_assistant_message(response)
```

**Agent Framework** — single call:

```python
result = await agent.run(user_input)
```

## Feature Comparison

| | Direct API (`main.py`) | Semantic Kernel (`main_sk.py`) | Agent Framework (`main_agent_framework.py`) |
|---|---|---|---|
| **LLM required** | No | Yes (Azure OpenAI) | Yes (Azure OpenAI) |
| **Routing logic** | Hardcoded if/elif | LLM decides when to call tool | LLM decides when to call tool |
| **Responses** | Fixed mock strings | LLM-composed natural language | LLM-composed natural language |
| **Chat history** | None | Manual (`ChatHistory`) | Automatic |
| **Tool definition** | N/A | Class + `@kernel_function` | Plain function |
| **Setup complexity** | Minimal | Medium (Kernel + Service + Plugin + Agent) | Low (Agent + tools) |
| **Lines of code** | ~110 | ~150 | ~130 |
| **Cost per query** | Language API only | Language API + LLM inference | Language API + LLM inference |
| **Latency** | Low (~200ms) | Higher (+LLM round-trip) | Higher (+LLM round-trip) |
| **Multi-agent support** | No | Yes (GroupChat, Handoff) | Yes (Workflow, Orchestrations) |
| **Ecosystem** | Azure SDK only | SK plugins, planners, filters | A2A, MCP, multi-model |

## When to Use Which

### Direct API (`main.py`)
Best when you want **deterministic, predictable routing** with no LLM costs. The routing logic is explicit and easy to debug. Use this when your intents are well-defined and you don't need natural language responses.

### Semantic Kernel (`main_sk.py`)
Best when you're building a **larger application** that needs the Kernel's plugin ecosystem, planners, prompt templates, and filters. SK is mature and well-integrated with Azure services. The extra setup (Kernel + Service + Plugin) pays off when you have multiple plugins and agents that need to share state.

### Agent Framework (`main_agent_framework.py`)
Best for **new projects** that want the simplest possible agent setup. The Agent Framework is Microsoft's latest effort, unifying SK and AutoGen. Less boilerplate, plain functions as tools, and built-in support for multi-agent orchestrations (workflows, handoffs). Being newer, the API may evolve more rapidly.

## Running

```bash
# Direct API (no LLM needed)
uv run main.py

# Semantic Kernel (requires Azure OpenAI)
uv run main_sk.py

# Agent Framework (requires Azure OpenAI)
uv run main_agent_framework.py
```

All three require `LANGUAGE_*` and `ORCHESTRATION_*` env vars. The SK and Agent Framework versions additionally require `AZURE_OPENAI_*` env vars. See `.env.example`.
