# 🎤 mcee — Programmatically use MCP without an agent

Get started by running `mcee <server> --help` on an installed mcp server.
`uv run mcee notion --help`


# Example

Claude using MCP 🥱

```
% time claude -p --dangerously-skip-permissions "Output only the ticket numbers of the most recent 5 tickets in Team1 triage queue unformatted"

TEAM1-3512
TEAM1-3511
TEAM1-3508
TEAM1-3507
TEAM1-3506
claude -p --dangerously-skip-permissions   2.89s user 1.03s system 19% cpu 19.964 total
```
Notice how it's wrong.

Shortcut using mcee 🏎️

```
%  time mcee linear-server list_issues --team=Team1 --state=Triage --limit=5 --order-by=createdAt | jq '.[] | .identifier'
"TEAM1-3515"
"TEAM1-3514"
"TEAM1-3511"
"TEAM1-3512"
"TEAM1-3386"
mcee linear-server list_issues --team=Team1 --state=Triage --limit=5   0.44s user 0.06s system 15% cpu 3.231 total
```

Pipe the result into `claude -p` or fan out to `xargs -L 1 claude -p`
