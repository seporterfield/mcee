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


async def get_all_tools(session):
    tools = await session.list_tools()
    return {tool.name.replace("_", "-") for tool in tools}


def print_usage(available_tools=None):
    print_message("Usage: uv run mcee <command> [options]")
    print_message("\nAvailable commands:")
    if available_tools:
        for tool in sorted(available_tools):
            print_message(f"  {tool}")
    else:
        print_message("  (Connect to see available commands)")
    print_message("\nExample: uv run mcee get-issue --id=OPT-123")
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
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    command = sys.argv[1]
    arguments = parse_arguments(sys.argv[2:])

    is_global_help = command in ["--help", "-h", "help"]
    if is_global_help:
        linear_creds = load_linear_credentials()
        config = {
            "mcpServers": {
                "linear": {
                    "url": linear_creds["serverUrl"],
                    "headers": {
                        "Authorization": f"Bearer {linear_creds['accessToken']}"
                    },
                }
            }
        }
        client = MCPClient.from_dict(config)
        await client.create_all_sessions()
        session = client.get_session("linear")
        available_tools = await get_all_tools(session)
        await client.close_all_sessions()
        print_usage(available_tools)
        sys.exit(0)

    tool_name = command.replace("-", "_")

    linear_creds = load_linear_credentials()

    config = {
        "mcpServers": {
            "linear": {
                "url": linear_creds["serverUrl"],
                "headers": {
                    "Authorization": f"Bearer {linear_creds['accessToken']}"
                },
            }
        }
    }

    client = MCPClient.from_dict(config)
    await client.create_all_sessions()

    session = client.get_session("linear")

    is_command_help = arguments.get("help")
    if is_command_help:
        tools = await session.list_tools()
        tool_schema = next((t for t in tools if t.name == tool_name), None)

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
        print_error(str(e))
        sys.exit(1)
    finally:
        await client.close_all_sessions()


def main_cli():
    asyncio.run(main())
