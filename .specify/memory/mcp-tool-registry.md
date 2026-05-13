# MCP Tool Registry

**Maintained by**: mcp_integrator skill
**Last updated**: 2026-02-19
**Rule**: Update this file every time an MCP server is added or a tool's sensitivity changes.

## Registered Tools

| Tool Name          | MCP Server      | Sensitive? | HITL Required | Invoking Skill       | Phase Added |
|--------------------|-----------------|------------|---------------|----------------------|-------------|
| send_email         | gmail-mcp       | YES        | YES           | ralph_wiggum_loop    | phase-2     |
| read_email         | gmail-mcp       | no         | no            | perception_engineer  | phase-2     |
| list_emails        | gmail-mcp       | no         | no            | perception_engineer  | phase-2     |
| add_label          | gmail-mcp       | no         | no            | ralph_wiggum_loop    | phase-2     |
| remove_label       | gmail-mcp       | no         | no            | ralph_wiggum_loop    | phase-2     |
| navigate           | browser-mcp     | no         | no            | perception_engineer  | phase-2     |
| click              | browser-mcp     | YES        | YES           | ralph_wiggum_loop    | phase-2     |
| fill               | browser-mcp     | YES        | YES           | ralph_wiggum_loop    | phase-2     |
| screenshot         | browser-mcp     | no         | no            | perception_engineer  | phase-2     |
| extract_text       | browser-mcp     | no         | no            | perception_engineer  | phase-2     |
| post_message       | slack-mcp       | YES        | YES           | ralph_wiggum_loop    | phase-2     |
| list_channels      | slack-mcp       | no         | no            | perception_engineer  | phase-2     |
| get_channel_history| slack-mcp       | no         | no            | perception_engineer  | phase-2     |
| add_reaction       | slack-mcp       | no         | no            | ralph_wiggum_loop    | phase-2     |
| create_event       | calendar-mcp    | YES        | YES           | ralph_wiggum_loop    | phase-2     |
| delete_event       | calendar-mcp    | YES        | YES           | ralph_wiggum_loop    | phase-2     |
| list_events        | calendar-mcp    | no         | no            | ralph_wiggum_loop    | phase-2     |
| check_availability | calendar-mcp    | no         | no            | ralph_wiggum_loop    | phase-2     |
| read_file          | filesystem-mcp  | no         | no            | ralph_wiggum_loop    | phase-1     |
| write_file         | filesystem-mcp  | no         | no            | ralph_wiggum_loop    | phase-1     |
| list_directory     | filesystem-mcp  | no         | no            | ralph_wiggum_loop    | phase-1     |
| move_file          | filesystem-mcp  | no         | no            | ralph_wiggum_loop    | phase-1     |

## HITL-Gated Tools Summary

These tools MUST NEVER be called without a file passing through `Needs_Action/` → `Approved/`:

- `send_email` (gmail-mcp)
- `click` (browser-mcp)
- `fill` (browser-mcp)
- `post_message` (slack-mcp)
- `create_event` (calendar-mcp)
- `delete_event` (calendar-mcp)

## MCP Servers Status

| Server Name     | Config Location             | Phase Target | Status  |
|-----------------|-----------------------------|--------------|---------|
| filesystem-mcp  | .claude/settings.json       | phase-1      | planned |
| gmail-mcp       | .claude/settings.json       | phase-2      | planned |
| browser-mcp     | .claude/settings.json       | phase-2      | planned |
| slack-mcp       | .claude/settings.json       | phase-2      | planned |
| calendar-mcp    | .claude/settings.json       | phase-2      | planned |

## Required Environment Variables

| Variable                  | Server(s)                  | Notes                              |
|---------------------------|----------------------------|------------------------------------|
| `VAULT_PATH`              | filesystem-mcp             | Absolute path to /AI_Employee_Vault |
| `PROJECT_PATH`            | filesystem-mcp             | Absolute path to phase source folder |
| `GOOGLE_CREDENTIALS_PATH` | gmail-mcp, calendar-mcp    | OAuth2 client credentials JSON path |
| `GOOGLE_TOKEN_PATH`       | gmail-mcp, calendar-mcp    | OAuth2 token JSON path              |
| `SLACK_BOT_TOKEN`         | slack-mcp                  | Bot OAuth token (xoxb-...)          |
| `SLACK_TEAM_ID`           | slack-mcp                  | Workspace team ID                   |
