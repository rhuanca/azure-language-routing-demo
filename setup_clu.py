"""Create, import utterances, train, and deploy a CLU project."""

import json
import os
import sys

from azure.ai.language.conversations.authoring import ConversationAuthoringClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

endpoint = os.environ.get("LANGUAGE_ENDPOINT", "")
key = os.environ.get("LANGUAGE_KEY", "")
project_name = os.environ.get("CLU_PROJECT_NAME", "")
deployment_name = os.environ.get("CLU_DEPLOYMENT_NAME", "")

if not endpoint or not key or not project_name or not deployment_name:
    print("Error: LANGUAGE_ENDPOINT, LANGUAGE_KEY, CLU_PROJECT_NAME, and CLU_DEPLOYMENT_NAME must be set.")
    sys.exit(1)

model_name = f"{project_name}-model"
client = ConversationAuthoringClient(endpoint, AzureKeyCredential(key))

# Step 1: Import project data
print(f"Importing CLU project '{project_name}'...")
with open("clu_data.json") as f:
    data = json.load(f)

data["metadata"]["projectName"] = project_name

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

print("\nCLU is ready!")
