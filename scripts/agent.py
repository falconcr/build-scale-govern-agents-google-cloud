"""Workshop helpers.

Usage:
    uv run python scripts/agent.py create-memory-bank   # prints MEMORY_BANK=... for .env
    uv run python scripts/agent.py delete-memory-bank
    uv run python scripts/agent.py url                  # query URL of the deployed agent
    uv run python scripts/agent.py identity             # IAM principal of the deployed agent
    uv run python scripts/agent.py delete               # delete the deployed agent
"""

import json
import os
import sys
from pathlib import Path

import vertexai
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / "deployment_metadata.json"
COMMANDS = {"create-memory-bank", "delete-memory-bank", "url", "identity", "delete"}

load_dotenv(ROOT / ".env")


def client(project: str, location: str) -> vertexai.Client:
    return vertexai.Client(
        project=project, location=location, http_options={"api_version": "v1beta1"}
    )


def deployed_agent() -> tuple[str, str, str]:
    if not META.exists():
        sys.exit("deployment_metadata.json not found. Deploy the agent first (Step 8).")
    name = json.loads(META.read_text())["remote_agent_runtime_id"]
    _, project, _, location, *_ = name.split("/")
    return name, project, location


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    cmd = sys.argv[1]

    if cmd == "create-memory-bank":
        project = os.environ["GOOGLE_CLOUD_PROJECT"]
        location = os.environ.get("REGION", "us-central1")
        engine = client(project, location).agent_engines.create(
            config={"display_name": "yeg-memory-bank"}
        )
        print(f"MEMORY_BANK={engine.api_resource.name}")

    elif cmd == "delete-memory-bank":
        name = os.environ.get("MEMORY_BANK")
        if not name:
            sys.exit("MEMORY_BANK is not set in .env")
        _, project, _, location, *_ = name.split("/")
        client(project, location).agent_engines.delete(name=name, force=True)
        print(f"Deleted {name}")

    elif cmd == "url":
        name, _, location = deployed_agent()
        print(f"https://{location}-aiplatform.googleapis.com/v1/{name}")

    elif cmd == "identity":
        name, project, location = deployed_agent()
        agent = client(project, location).agent_engines.get(name=name)
        print(f"principal://{agent.api_resource.spec.effective_identity}")

    elif cmd == "delete":
        name, project, location = deployed_agent()
        client(project, location).agent_engines.delete(name=name, force=True)
        print(f"Deleted {name}")


if __name__ == "__main__":
    main()
