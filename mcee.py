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


def load_mcp_credentials(server_group):
    credentials_path = Path.home() / ".claude" / ".credentials.json"
    with open(credentials_path) as f:
        credentials = json.load(f)

    mcp_oauth = credentials["mcpOAuth"]
    for key, value in mcp_oauth.items():
        if server_group in key.lower():
            # Extract server name from key (format: "linear-server|56dfde...")
            server_name = key.split("|")[0]
            return server_name, value

    raise ValueError(f"No {server_group} credentials found")


async def get_all_tools(session):
    tools = await session.list_tools()
    return {tool.name for tool in tools}


def print_usage(server_group=None, available_tools=None):
    if server_group:
        tools_list = (
            "\n".join(f"  {tool}" for tool in sorted(available_tools))
            if available_tools
            else "  (Connect to see available commands)"
        )
        print_message(
            f"Usage: uv run mcee {server_group} <command> [options]\n"
            "\n"
            "Available commands:\n"
            f"{tools_list}\n"
            "\n"
            f"Example: uv run mcee {server_group} get-issue --id=OPT-123\n"
            "\n"
            "Use --help with any command to see its specific parameters"
        )
    else:
        print_message(
            "Usage: uv run mcee <server_group> <command> [options]\n"
            "\n"
            "Example: uv run mcee linear get-issue --id=OPT-123\n"
            "         uv run mcee linear --help\n"
            "\n"
            "<server_group> should match an MCP server in your credentials (e.g., 'linear', 'notion')"
        )


def parse_arguments(args):
    parsed = {}
    for arg in args:
        if arg.startswith("--"):
            if "=" in arg:
                key, value = arg[2:].split("=", 1)
                # Try to parse as JSON first (handles arrays, objects, strings)
                if value.startswith(("[", "{", '"')):
                    parsed[key] = json.loads(value)
                # Try to parse as number
                elif value.replace(".", "", 1).replace("-", "", 1).isdigit():
                    parsed[key] = int(value) if "." not in value else float(value)
                # Try to parse as boolean
                elif value.lower() in ("true", "false"):
                    parsed[key] = value.lower() == "true"
                # Keep as string
                else:
                    parsed[key] = value
            else:
                parsed[arg[2:]] = True
    return parsed


async def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    server_group = sys.argv[1]

    if len(sys.argv) < 3:
        try:
            server_name, server_creds = load_mcp_credentials(server_group)
        except ValueError as e:
            print_error(str(e))
            print_usage()
            sys.exit(1)
        config = {
            "mcpServers": {
                server_name: {
                    "url": server_creds["serverUrl"],
                    "headers": {
                        "Authorization": f"Bearer {server_creds['accessToken']}"
                    },
                }
            }
        }
        client = MCPClient.from_dict(config)
        await client.create_all_sessions()
        session = client.get_session(server_name)
        available_tools = await get_all_tools(session)
        await client.close_all_sessions()
        print_usage(server_group, available_tools)
        sys.exit(1)

    command = sys.argv[2]
    arguments = parse_arguments(sys.argv[3:])

    server_name, server_creds = load_mcp_credentials(server_group)

    config = {
        "mcpServers": {
            server_name: {
                "url": server_creds["serverUrl"],
                "headers": {"Authorization": f"Bearer {server_creds['accessToken']}"},
            }
        }
    }
    is_global_help = command in ["--help", "-h", "help"]
    if is_global_help:
        client = MCPClient.from_dict(config)
        await client.create_all_sessions()
        session = client.get_session(server_name)
        available_tools = await get_all_tools(session)
        await client.close_all_sessions()
        print_usage(server_group, available_tools)
        sys.exit(0)

    client = MCPClient.from_dict(config)
    await client.create_all_sessions()

    session = client.get_session(server_name)

    is_command_help = arguments.get("help")
    if is_command_help:
        tools = await session.list_tools()
        tool_schema = next((t for t in tools if t.name == command), None)

        if tool_schema:
            print_message(
                f"Tool: {command}\n"
                "\n"
                f"Description: {tool_schema.description}\n"
                "\n"
                "Input Schema:\n"
                f"{json.dumps(tool_schema.inputSchema, indent=2)}"
            )
        else:
            print_error(f"Tool schema not found for '{command}'")

        await client.close_all_sessions()
        sys.exit(0)

    try:
        result = await session.call_tool(name=command, arguments=arguments)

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
