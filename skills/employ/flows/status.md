# Status

**Reads:** `<ws>/applications/log.json`.
**Tools (lead):** `mcp__claude-in-chrome__tabs_context_mcp`, `mcp__claude-in-chrome__list_connected_browsers`, `mcp__claude-in-chrome__navigate`, `mcp__claude-in-chrome__get_page_text`, `mcp__claude-in-chrome__tabs_close_mcp`.

Open `https://my.greenhouse.io/applications`, read every application with its status, save the page text to
`<ws>/evidence/<date>/greenhouse-applications.md`, update `log.json`, and report in a short table:
company, role, applied date, status, and the next step if there is one. Journal the changes and
update `state.md`. Close the report with the SDLC stage and next gate from
`employmentcrew sdlc status --ws <ws>`.
