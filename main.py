import asyncio
import os
import sys

from azure.ai.language.conversations import ConversationAnalysisClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
from semantic_kernel import Kernel

load_dotenv()

LANGUAGE_ENDPOINT = os.environ.get("LANGUAGE_ENDPOINT", "")
LANGUAGE_KEY = os.environ.get("LANGUAGE_KEY", "")
ORCHESTRATION_PROJECT_NAME = os.environ.get("ORCHESTRATION_PROJECT_NAME", "")
ORCHESTRATION_DEPLOYMENT_NAME = os.environ.get("ORCHESTRATION_DEPLOYMENT_NAME", "")
ORCHESTRATION_CONFIDENCE_THRESHOLD = float(os.environ.get("ORCHESTRATION_CONFIDENCE_THRESHOLD", "0.5"))


async def main():
    if not LANGUAGE_ENDPOINT or not LANGUAGE_KEY:
        print("Error: LANGUAGE_ENDPOINT and LANGUAGE_KEY must be set.")
        sys.exit(1)
    if not ORCHESTRATION_PROJECT_NAME or not ORCHESTRATION_DEPLOYMENT_NAME:
        print("Error: ORCHESTRATION_PROJECT_NAME and ORCHESTRATION_DEPLOYMENT_NAME must be set.")
        sys.exit(1)

    credential = AzureKeyCredential(LANGUAGE_KEY)
    client = ConversationAnalysisClient(LANGUAGE_ENDPOINT, credential)

    print("Config loaded:")
    print(f"  Endpoint:        {LANGUAGE_ENDPOINT}")
    print(f"  Orchestration:   {ORCHESTRATION_PROJECT_NAME} / {ORCHESTRATION_DEPLOYMENT_NAME}")
    print(f"  Orch threshold:  {ORCHESTRATION_CONFIDENCE_THRESHOLD}")
    print()
    print("Ready. Type 'quit' to exit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input or user_input.lower() == "quit":
            break

        result = query_orchestration(client, user_input)

        if result["confidence"] < ORCHESTRATION_CONFIDENCE_THRESHOLD:
            print(f"[ROUTE] Fallback (confidence: {result['confidence']:.2f})")
            print("Bot: [MOCK] I can only help with orders and FAQs.\n")
        elif result["kind"] == "QuestionAnswering":
            print(f"[ROUTE] CQA (confidence: {result['confidence']:.2f})")
            print(f"Bot: {result['answer']}\n")
        elif result["kind"] == "Conversation":
            entities_str = ", ".join(f"{e['category']}: {e['text']}" for e in result["entities"])
            print(f"[ROUTE] CLU → intent={result['intent']}, entities=[{entities_str}] (confidence: {result['confidence']:.2f})")
            print(f"Bot: {handle_intent(result['intent'], result['entities'])}\n")
        else:
            print(f"[ROUTE] Fallback (unexpected kind: {result['kind']})")
            print("Bot: [MOCK] I can only help with orders and FAQs.\n")


def query_orchestration(client: ConversationAnalysisClient, text: str) -> dict:
    response = client.analyze_conversation(
        task={
            "kind": "Conversation",
            "analysisInput": {
                "conversationItem": {
                    "id": "1",
                    "participantId": "user",
                    "text": text,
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
        return {"kind": kind, "confidence": confidence, "answer": answer}

    if kind == "Conversation":
        clu_prediction = intent_result["result"]["prediction"]
        intent = clu_prediction["topIntent"]
        entities = [
            {"category": e["category"], "text": e["text"]}
            for e in clu_prediction.get("entities", [])
        ]
        return {"kind": kind, "confidence": confidence, "intent": intent, "entities": entities}

    return {"kind": kind, "confidence": confidence}


def handle_intent(intent: str, entities: list) -> str:
    order_id = next(
        (e["text"] for e in entities if e["category"] == "OrderId"), "???",
    )
    handlers = {
        "OrderStatus": f"[MOCK] Order #{order_id} is currently being shipped.",
        "OrderCancellation": f"[MOCK] Order #{order_id} has been cancelled.",
        "OrderRefund": f"[MOCK] Refund for order #{order_id} has been initiated.",
    }
    return handlers.get(intent, f"[MOCK] I don't know how to handle intent: {intent}")


if __name__ == "__main__":
    asyncio.run(main())
