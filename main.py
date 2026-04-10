import asyncio
import os
import sys

from azure.ai.language.conversations import ConversationAnalysisClient
from azure.ai.language.questionanswering import QuestionAnsweringClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
from semantic_kernel import Kernel

load_dotenv()

LANGUAGE_ENDPOINT = os.environ.get("LANGUAGE_ENDPOINT", "")
LANGUAGE_KEY = os.environ.get("LANGUAGE_KEY", "")
CLU_PROJECT_NAME = os.environ.get("CLU_PROJECT_NAME", "")
CLU_DEPLOYMENT_NAME = os.environ.get("CLU_DEPLOYMENT_NAME", "")
CLU_CONFIDENCE_THRESHOLD = float(os.environ.get("CLU_CONFIDENCE_THRESHOLD", "0.5"))
CQA_PROJECT_NAME = os.environ.get("CQA_PROJECT_NAME", "")
CQA_DEPLOYMENT_NAME = os.environ.get("CQA_DEPLOYMENT_NAME", "production")
CQA_CONFIDENCE_THRESHOLD = float(os.environ.get("CQA_CONFIDENCE_THRESHOLD", "0.5"))


async def main():
    if not LANGUAGE_ENDPOINT or not LANGUAGE_KEY:
        print("Error: LANGUAGE_ENDPOINT and LANGUAGE_KEY must be set.")
        sys.exit(1)
    if not CLU_PROJECT_NAME or not CLU_DEPLOYMENT_NAME:
        print("Error: CLU_PROJECT_NAME and CLU_DEPLOYMENT_NAME must be set.")
        sys.exit(1)
    if not CQA_PROJECT_NAME:
        print("Error: CQA_PROJECT_NAME must be set.")
        sys.exit(1)

    kernel = Kernel()
    credential = AzureKeyCredential(LANGUAGE_KEY)
    cqa_client = QuestionAnsweringClient(LANGUAGE_ENDPOINT, credential)
    clu_client = ConversationAnalysisClient(LANGUAGE_ENDPOINT, credential)

    print("Config loaded:")
    print(f"  Endpoint:       {LANGUAGE_ENDPOINT}")
    print(f"  CLU project:    {CLU_PROJECT_NAME} / {CLU_DEPLOYMENT_NAME}")
    print(f"  CLU threshold:  {CLU_CONFIDENCE_THRESHOLD}")
    print(f"  CQA project:    {CQA_PROJECT_NAME} / {CQA_DEPLOYMENT_NAME}")
    print(f"  CQA threshold:  {CQA_CONFIDENCE_THRESHOLD}")
    print()
    print("Ready. Type 'quit' to exit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input or user_input.lower() == "quit":
            break

        # 1. Try CQA first (FAQ path)
        cqa_answer, cqa_conf = query_cqa(cqa_client, user_input)
        if cqa_conf >= CQA_CONFIDENCE_THRESHOLD:
            print(f"[ROUTE] CQA (confidence: {cqa_conf:.2f})")
            print(f"Bot: {cqa_answer}\n")
            continue

        # 2. Try CLU (intent + entities)
        intent, entities, clu_conf = query_clu(clu_client, user_input)
        if clu_conf >= CLU_CONFIDENCE_THRESHOLD and intent != "None":
            entities_str = ", ".join(f"{e['category']}: {e['text']}" for e in entities)
            print(f"[ROUTE] CLU → intent={intent}, entities=[{entities_str}] (confidence: {clu_conf:.2f})")
            print(f"Bot: {handle_intent(intent, entities)}\n")
            continue

        # 3. Fallback
        print(f"[ROUTE] Fallback (CQA confidence: {cqa_conf:.2f}, CLU confidence: {clu_conf:.2f})")
        print("Bot: [MOCK] I can only help with orders and FAQs.\n")


def query_cqa(client: QuestionAnsweringClient, question: str) -> tuple[str, float]:
    response = client.get_answers(
        question=question,
        project_name=CQA_PROJECT_NAME,
        deployment_name=CQA_DEPLOYMENT_NAME,
    )
    if response.answers:
        top = response.answers[0]
        return top.answer, top.confidence
    return "", 0.0


def query_clu(client: ConversationAnalysisClient, text: str) -> tuple[str, list, float]:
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
                "projectName": CLU_PROJECT_NAME,
                "deploymentName": CLU_DEPLOYMENT_NAME,
            },
        }
    )
    prediction = response["result"]["prediction"]
    intent = prediction["topIntent"]
    confidence = prediction["intents"][0]["confidenceScore"]
    entities = [
        {"category": e["category"], "text": e["text"]}
        for e in prediction.get("entities", [])
    ]
    return intent, entities, confidence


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
