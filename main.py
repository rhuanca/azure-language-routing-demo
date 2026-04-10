import asyncio
import os
import sys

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

        # Try CQA first
        answer, confidence = query_cqa(cqa_client, user_input)
        if confidence >= CQA_CONFIDENCE_THRESHOLD:
            print(f"[ROUTE] CQA (confidence: {confidence:.2f})")
            print(f"Bot: {answer}\n")
        else:
            print(f"[ROUTE] Fallback (CQA confidence: {confidence:.2f})")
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


if __name__ == "__main__":
    asyncio.run(main())
