"""Create, import, train, and deploy an Orchestration Workflow project that links CLU and CQA."""

import json
import os
import sys

from azure.ai.language.conversations.authoring import ConversationAuthoringClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

endpoint = os.environ.get("LANGUAGE_ENDPOINT", "")
key = os.environ.get("LANGUAGE_KEY", "")
project_name = os.environ.get("ORCHESTRATION_PROJECT_NAME", "")
deployment_name = os.environ.get("ORCHESTRATION_DEPLOYMENT_NAME", "")
clu_project_name = os.environ.get("CLU_PROJECT_NAME", "")
clu_deployment_name = os.environ.get("CLU_DEPLOYMENT_NAME", "")
cqa_project_name = os.environ.get("CQA_PROJECT_NAME", "")

if not all([endpoint, key, project_name, deployment_name, clu_project_name, clu_deployment_name, cqa_project_name]):
    print("Error: All env vars must be set: LANGUAGE_ENDPOINT, LANGUAGE_KEY,")
    print("  ORCHESTRATION_PROJECT_NAME, ORCHESTRATION_DEPLOYMENT_NAME,")
    print("  CLU_PROJECT_NAME, CLU_DEPLOYMENT_NAME, CQA_PROJECT_NAME")
    sys.exit(1)

model_name = f"{project_name}-model"
client = ConversationAuthoringClient(endpoint, AzureKeyCredential(key))

# Step 1: Import project with CLU/CQA links
print(f"Importing Orchestration project '{project_name}'...")
with open("orchestration_data.json") as f:
    data = json.load(f)

data["metadata"]["projectName"] = project_name
clu_intent = data["assets"]["intents"][0]
cqa_intent = data["assets"]["intents"][1]
clu_intent["orchestration"]["conversationOrchestration"]["projectName"] = clu_project_name
clu_intent["orchestration"]["conversationOrchestration"]["deploymentName"] = clu_deployment_name
cqa_intent["orchestration"]["questionAnsweringOrchestration"]["projectName"] = cqa_project_name

poller = client.begin_import_project(project_name=project_name, project=data)
poller.result()
print("Import complete.")

# Step 2: Train model
print(f"Training model '{model_name}' (this may take a few minutes)...")
poller = client.begin_train(
    project_name=project_name,
    configuration={"modelLabel": model_name, "trainingMode": "standard"},
)
poller.result()
print("Training complete.")

# Step 3: Deploy
print(f"Deploying '{deployment_name}'...")
poller = client.begin_deploy_project(
    project_name=project_name,
    deployment_name=deployment_name,
    deployment={"trainedModelLabel": model_name},
)
poller.result()
print("Deployment complete.")

print("\nOrchestration is ready!")
