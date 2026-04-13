"""Microsoft Agent Framework variation — LLM agent with orchestration tool."""

import asyncio
import json
import os
import sys
from typing import Annotated

from azure.ai.language.conversations import ConversationAnalysisClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
from pydantic import Field

load_dotenv()

LANGUAGE_ENDPOINT = os.environ.get("LANGUAGE_ENDPOINT", "")
LANGUAGE_KEY = os.environ.get("LANGUAGE_KEY", "")
ORCHESTRATION_PROJECT_NAME = os.environ.get("ORCHESTRATION_PROJECT_NAME", "")
ORCHESTRATION_DEPLOYMENT_NAME = os.environ.get("ORCHESTRATION_DEPLOYMENT_NAME", "")
AZURE_OPENAI_ENDPOINT = os.environ.get("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.environ.get("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_DEPLOYMENT_NAME = os.environ.get("AZURE_OPENAI_DEPLOYMENT_NAME", "")

# Initialize Language client at module level (used by the tool function)
_lang_client: ConversationAnalysisClient | None = None


def route_query(
    query: Annotated[str, Field(description="The user's question or request")],
) -> str:
    """Route a user query through Azure AI Language to get an answer from FAQ or extract order intent. Use this for ANY user question or request."""
    response = _lang_client.analyze_conversation(
        task={
            "kind": "Conversation",
            "analysisInput": {
                "conversationItem": {
                    "id": "1",
                    "participantId": "user",
                    "text": query,
                }
            },
            "parameters": {
                "projectName": ORCHESTRATION_PROJECT_NAME,
                "deploymentName": ORCHESTRATION_DEPLOYMENT_NAME,
            },
        }
    )
    prediction = response["result"]["prediction"]
    top_intent = prediction["topIntent"]
    intent_result = prediction["intents"][top_intent]
    confidence = intent_result["confidenceScore"]
    kind = intent_result["targetProjectKind"]

    if kind == "QuestionAnswering":
        answers = intent_result["result"]["answers"]
        answer = answers[0]["answer"] if answers else "No answer found"
        print(f"  [ROUTE] CQA (confidence: {confidence:.2f})")
        return json.dumps({"route": "CQA", "confidence": confidence, "answer": answer})

    if kind == "Conversation":
        clu_prediction = intent_result["result"]["prediction"]
        intent = clu_prediction["topIntent"]
        entities = [
            {"category": e["category"], "text": e["text"]}
            for e in clu_prediction.get("entities", [])
        ]
        order_id = next(
            (e["text"] for e in entities if e["category"] == "OrderId"), None,
        )
        print(f"  [ROUTE] CLU → intent={intent}, entities={entities} (confidence: {confidence:.2f})")
        return json.dumps({
            "route": "CLU",
            "confidence": confidence,
            "intent": intent,
            "entities": entities,
            "order_id": order_id,
        })

    print(f"  [ROUTE] Fallback (confidence: {confidence:.2f})")
    return json.dumps({"route": "Fallback", "confidence": confidence})


SYSTEM_PROMPT = """You are a customer support assistant for an online store.
You have access to a route_query tool that routes questions through Azure AI Language.

For EVERY user message, call route_query with the user's text.
Then respond based on the result:
- If route is CQA: answer using the FAQ answer provided.
- If route is CLU: respond with a mock action based on the intent (OrderStatus, OrderCancellation, OrderRefund).
- If route is Fallback: politely say you can only help with orders and FAQs.

Keep responses concise and helpful."""


async def main():
    global _lang_client

    if not all([LANGUAGE_ENDPOINT, LANGUAGE_KEY, ORCHESTRATION_PROJECT_NAME,
                ORCHESTRATION_DEPLOYMENT_NAME, AZURE_OPENAI_ENDPOINT,
                AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT_NAME]):
        print("Error: All env vars must be set (LANGUAGE_*, ORCHESTRATION_*, AZURE_OPENAI_*)")
        sys.exit(1)

    from agent_framework import Agent
    from agent_framework.openai import AzureOpenAIChatClient

    _lang_client = ConversationAnalysisClient(
        LANGUAGE_ENDPOINT, AzureKeyCredential(LANGUAGE_KEY)
    )

    agent = Agent(
        client=AzureOpenAIChatClient(
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_API_KEY,
            model=AZURE_OPENAI_DEPLOYMENT_NAME,
        ),
        instructions=SYSTEM_PROMPT,
        tools=[route_query],
    )

    print("Agent Framework agent ready. Type 'quit' to exit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input or user_input.lower() == "quit":
            break

        result = await agent.run(user_input)
        print(f"Bot: {result}\n")


if __name__ == "__main__":
    asyncio.run(main())
