# 🎹 mcee — Programmatically use MCP without an agent

Get started by running `mcee <server> --help` on an installed mcp server.
`uv run mcee notion --help`


# Example

Claude using MCP 🥱

```
% time claude -p --dangerously-skip-permissions "Output only the ticket numbers of the most recent 5 tickets in optimize triage queue unformatted"

OPTI-3512
OPTI-3511
OPTI-3508
OPTI-3507
OPTI-3506
claude -p --dangerously-skip-permissions   2.89s user 1.03s system 19% cpu 19.964 total
```
Notice how it's wrong.

Shortcut using mcee 🏎️

```
%  time mcee linear-server list_issues --team=Optimize --state=Triage --limit=5 --order-by=createdAt | jq '.[] | .identifier'
"OPTI-3515"
"OPTI-3514"
"OPTI-3511"
"OPTI-3512"
"OPTI-3386"
mcee linear-server list_issues --team=Optimize --state=Triage --limit=5   0.44s user 0.06s system 15% cpu 3.231 total
```

Pipe the result into `claude -p` or fan out to `xargs -L 1 claude -p`
