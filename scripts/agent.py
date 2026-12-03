"""Helpers for the deployed agent.

Usage:
    uv run python scripts/agent.py identity   # print the agent's IAM principal
    uv run python scripts/agent.py url        # print the query URL
    uv run python scripts/agent.py delete     # delete the deployed agent
"""

import json
import sys
from pathlib import Path

import vertexai

META = Path(__file__).resolve().parent.parent / "deployment_metadata.json"


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"identity", "url", "delete"}:
        sys.exit(__doc__)
    if not META.exists():
        sys.exit("deployment_metadata.json not found. Deploy the agent first.")

    name = json.loads(META.read_text())["remote_agent_runtime_id"]
    _, project, _, location, *_ = name.split("/")

    if sys.argv[1] == "url":
        print(f"https://{location}-aiplatform.googleapis.com/v1/{name}")
        return

    client = vertexai.Client(
        project=project, location=location, http_options={"api_version": "v1beta1"}
    )
    if sys.argv[1] == "identity":
        agent = client.agent_engines.get(name=name)
        print(f"principal://{agent.api_resource.spec.effective_identity}")
    else:
        client.agent_engines.delete(name=name, force=True)
        print(f"Deleted {name}")


if __name__ == "__main__":
    main()
