#!/usr/bin/env python3
# /// script
# dependencies = ["mcp-use"]
# ///

import asyncio
import json
from pathlib import Path
from mcp_use import MCPClient


def load_linear_credentials():
    credentials_path = Path.home() / ".claude" / ".credentials.json"
    with open(credentials_path) as f:
        credentials = json.load(f)

    mcp_oauth = credentials["mcpOAuth"]
    for key, value in mcp_oauth.items():
        if "linear" in key.lower():
            return value

    raise ValueError("No Linear credentials found")


async def main():
    linear_creds = load_linear_credentials()

    config = {
        "mcpServers": {
            "linear": {
                "url": linear_creds["serverUrl"],
                "headers": {
                    "Authorization": f"Bearer {linear_creds['accessToken']}"
                }
            }
        }
    }

    client = MCPClient.from_dict(config)
    await client.create_all_sessions()

    session = client.get_session("linear")

    result = await session.call_tool(
        name="list_issues",
        arguments={
            "state": "triage",
            "team": "optimize",
            "limit": 5
        }
    )

    issues = json.loads(result.content[0].text)

    for issue in issues:
        print(f"{issue['identifier']}: {issue['title']}")
        print(f"  URL: {issue['url']}")

    await client.close_all_sessions()


asyncio.run(main())
