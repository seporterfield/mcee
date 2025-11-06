#!/usr/bin/env python3

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

os.environ["MCP_USE_ANONYMIZED_TELEMETRY"] = "false"


from mcp_use import MCPClient

logger = logging.getLogger("mcp_use")
logger.disabled = True

READ_ONLY_TOOLS = {
    "list-comments",
    "list-cycles",
    "get-document",
    "list-documents",
    "get-issue",
    "list-issues",
    "list-issue-statuses",
    "get-issue-status",
    "list-issue-labels",
    "list-projects",
    "get-project",
    "list-project-labels",
    "list-teams",
    "get-team",
    "list-users",
    "get-user",
    "search-documentation",
}


def print_message(message):
    print(message, file=sys.__stdout__)


def print_error(message):
    print(f"Error: {message}", file=sys.__stderr__)


def load_linear_credentials():
    credentials_path = Path.home() / ".claude" / ".credentials.json"
    with open(credentials_path) as f:
        credentials = json.load(f)

    mcp_oauth = credentials["mcpOAuth"]
    for key, value in mcp_oauth.items():
        if "linear" in key.lower():
            return value

    raise ValueError("No Linear credentials found")


def print_usage():
    print_message("Usage: uvx mcee <command> [options]")
    print_message("\nAvailable read-only commands:")
    for tool in sorted(READ_ONLY_TOOLS):
        print_message(f"  {tool}")
    print_message("\nExample: uvx mcee get-issue --id=OPT-123")
    print_message("\nUse --help with any command to see its specific parameters")


def parse_arguments(args):
    parsed = {}
    for arg in args:
        if arg.startswith("--"):
            if "=" in arg:
                key, value = arg[2:].split("=", 1)
                parsed[key] = (
                    json.loads(value) if value.startswith(("[", "{", '"')) else value
                )
            else:
                parsed[arg[2:]] = True
    return parsed


async def main():
    sys.stderr = open(os.devnull, "w")

    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    command = sys.argv[1]

    if command in ["--help", "-h", "help"]:
        print_usage()
        sys.exit(0)

    tool_name = command.replace("-", "_")

    if command not in READ_ONLY_TOOLS:
        print_error(f"Unknown or unsupported command '{command}'")
        print_error("\nThis tool only supports read-only Linear operations.")
        print_usage()
        sys.exit(1)

    arguments = parse_arguments(sys.argv[2:])

    linear_creds = load_linear_credentials()

    config = {
        "mcpServers": {
            "linear": {
                "url": linear_creds["serverUrl"],
                "headers": {"Authorization": f"Bearer {linear_creds['accessToken']}"},
            }
        }
    }

    client = MCPClient.from_dict(config)
    await client.create_all_sessions()

    session = client.get_session("linear")

    if "help" in arguments:
        # Get the tool schema from the MCP server
        tools = await session.list_tools()
        tool_schema = next((t for t in tools.tools if t.name == tool_name), None)

        if tool_schema:
            print_message(f"Tool: {command}")
            print_message(f"\nDescription: {tool_schema.description}")
            print_message("\nInput Schema:")
            print_message(json.dumps(tool_schema.inputSchema, indent=2))
        else:
            print_error(f"Tool schema not found for '{command}'")

        await client.close_all_sessions()
        sys.exit(0)

    try:
        result = await session.call_tool(name=tool_name, arguments=arguments)

        if result.content:
            for content_item in result.content:
                if hasattr(content_item, "text"):
                    data = json.loads(content_item.text)
                    print_message(json.dumps(data, indent=2))
        else:
            print_error("No content returned from the tool")
    except Exception as e:
        error_msg = str(e)
        print_error(f"Error: {error_msg}")

        # If it's a parameter validation error, provide coaching
        if "Invalid arguments" in error_msg or "-32602" in error_msg:
            print_error("\nArguments must be provided in --key=value format.")
            print_error(f"Example: uvx mcee {command} --param1=value1 --param2=value2")
            print_error("\nFor detailed parameter information, run:")
            print_error(f"  uvx mcee {command} --help")

        sys.exit(1)
    finally:
        await client.close_all_sessions()


def main_cli():
    asyncio.run(main())
