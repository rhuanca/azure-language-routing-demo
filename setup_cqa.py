"""Create, import Q&A pairs, and deploy a CQA project."""

import json
import os
import sys

from azure.ai.language.questionanswering.authoring import AuthoringClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

endpoint = os.environ.get("LANGUAGE_ENDPOINT", "")
key = os.environ.get("LANGUAGE_KEY", "")
project_name = os.environ.get("CQA_PROJECT_NAME", "")
deployment_name = os.environ.get("CQA_DEPLOYMENT_NAME", "production")

if not endpoint or not key or not project_name:
    print("Error: LANGUAGE_ENDPOINT, LANGUAGE_KEY, and CQA_PROJECT_NAME must be set.")
    sys.exit(1)

client = AuthoringClient(endpoint, AzureKeyCredential(key))

# Create project if it doesn't exist
projects = client.list_projects()
project_names = [p["projectName"] for p in projects]

if project_name not in project_names:
    print(f"Creating CQA project '{project_name}'...")
    client.create_project(
        project_name=project_name,
        options={
            "description": "Test CQA project",
            "language": "en",
            "multilingualResource": False,
            "settings": {"defaultAnswer": "No answer found"},
        },
    )
    print("Project created.")
else:
    print(f"Project '{project_name}' already exists.")

# Import Q&A pairs
print("Importing Q&A pairs...")
with open("cqa_data.json") as f:
    data = json.load(f)

poller = client.begin_import_assets(project_name=project_name, options=data)
poller.result()
print("Import complete.")

# Deploy
deployments = client.list_deployments(project_name=project_name)
deployment_names = [d["deploymentName"] for d in deployments]

if deployment_name not in deployment_names:
    print(f"Deploying '{deployment_name}'...")
    poller = client.begin_deploy_project(
        project_name=project_name, deployment_name=deployment_name
    )
    poller.result()
    print("Deployment complete.")
else:
    print(f"Deployment '{deployment_name}' already exists. Redeploying...")
    poller = client.begin_deploy_project(
        project_name=project_name, deployment_name=deployment_name
    )
    poller.result()
    print("Redeployment complete.")

print("\nCQA is ready!")
