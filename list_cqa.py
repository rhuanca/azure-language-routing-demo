"""List all Q&A pairs in the CQA project."""

import os
import sys

from azure.ai.language.questionanswering.authoring import AuthoringClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

endpoint = os.environ.get("LANGUAGE_ENDPOINT", "")
key = os.environ.get("LANGUAGE_KEY", "")
project_name = os.environ.get("CQA_PROJECT_NAME", "")

if not endpoint or not key or not project_name:
    print("Error: LANGUAGE_ENDPOINT, LANGUAGE_KEY, and CQA_PROJECT_NAME must be set.")
    sys.exit(1)

client = AuthoringClient(endpoint, AzureKeyCredential(key))

qnas = client.list_qnas(project_name=project_name)

for qna in qnas:
    print(f"--- Q&A #{qna['id']} ---")
    print(f"  Questions: {', '.join(qna.get('questions', []))}")
    print(f"  Answer:    {qna.get('answer', '')}")
    print()
