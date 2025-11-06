# 🎹 mcp-cli — Programmatically use MCP without an agent

`MCP_USE_ANONYMIZED_TELEMETRY=false uv run main.py`


# Example

Claude using MCP 🥱

```
%  time claude -p "Output the ticket numbers of the most recent 5 tickets in optimize triage queue"
Here are the ticket numbers for the most recent 5 tickets in the optimize triage queue: ...
claude -p   2.75s user 0.94s system 21% cpu 17.544 total
```

Shortcut using mcp-cli 🏎️

```
%  time MCP_USE_ANONYMIZED_TELEMETRY=false uv run main.py
OPTI-3512: Investigate ...
MCP_USE_ANONYMIZED_TELEMETRY=false uv run main.py  0.45s user 0.07s system 16% cpu 3.175 total
```

Pipe the result into `claude -p` or fan out to `xargs -L 1 claude -p`
