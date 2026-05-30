# hubspot-mcp

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/MCP-compatible-green.svg)](https://modelcontextprotocol.io)

MCP server for [HubSpot CRM v3 REST API](https://developers.hubspot.com/docs/api/crm/contacts). 5 tools for AI agents to list contacts, run filter-based searches, list companies, list deals, and create new contacts (env-gated).

As of May 2026 HubSpot does not ship an official MCP server. The community attempts in the wild are fragmented and only cover narrow slices of HubSpot's massive CRM + Sales + Marketing + Service footprint. This release is a polished, complete, install-ready alternative.

## The 5 tools

| Tool | HubSpot endpoint | Operation |
|---|---|---|
| `list_contacts` | GET /crm/v3/objects/contacts | List contacts, paginated. Read |
| `search_contacts` | POST /crm/v3/objects/contacts/search | Filter-based search with 13 operators (EQ, IN, BETWEEN, CONTAINS_TOKEN, etc.). Read |
| `list_companies` | GET /crm/v3/objects/companies | List companies, paginated. Read |
| `list_deals` | GET /crm/v3/objects/deals | List deals, paginated. Read |
| `create_contact` | POST /crm/v3/objects/contacts | Create a new contact. Write (env-gated) |

The `create_contact` tool is gated behind `HUBSPOT_ALLOW_WRITE=true` because creating a contact can fire downstream HubSpot workflows (marketing emails, sales-rep assignment, lifecycle-stage automations). An operator-level opt-in prevents an agent from accidentally enrolling someone in a campaign.

## Install

```bash
pip install hubspot-mcp
```

## Configure

```bash
export HUBSPOT_ACCESS_TOKEN="your-private-app-token-or-oauth-token"
export HUBSPOT_API_BASE="https://api.hubapi.com"   # optional, default shown
export HUBSPOT_ALLOW_WRITE="false"                 # set "true" to enable create_contact
```

Create a HubSpot Private App at https://app.hubspot.com (Settings -> Integrations -> Private Apps). Grant the scopes you need (`crm.objects.contacts.read`, `crm.objects.contacts.write`, `crm.objects.companies.read`, `crm.objects.deals.read`). The Private App access token is sent as `Authorization: Bearer <token>` on every request.

## Run

```bash
hubspot-mcp
```

The server speaks MCP over stdio. Wire it into Claude Desktop, Cursor, Cline, Goose, Continue, Hermes, or any MCP-compatible client:

```json
{
  "mcpServers": {
    "hubspot": {
      "command": "hubspot-mcp",
      "env": {
        "HUBSPOT_ACCESS_TOKEN": "your-token-here",
        "HUBSPOT_ALLOW_WRITE": "false"
      }
    }
  }
}
```

## Example queries

Once wired, an agent can:

- "List the first 50 contacts in our HubSpot."
- "Search contacts where lifecyclestage = 'opportunity' AND createdate > 2026-01-01."
- "List all companies with industry = 'Healthcare' and num_employees > 100."
- "List the top 25 deals by amount currently in our pipeline."
- "Create a contact for sarah@example.com with firstname Sarah, lastname Johnson, lifecyclestage 'lead'." (only with `HUBSPOT_ALLOW_WRITE=true`)

## Why this matters

HubSpot is the canonical CRM for mid-market and SMB operators. As HubSpot's Breeze AI surface rolls out agentic CRM workflows into the core product, the natural agent-to-HubSpot rail is exactly an MCP. Every workflow that ships into Breeze AI internally has a corresponding "I want my own agent to do this" external need, and that external need wants a clean MCP. This repo is the cleanest open-source path for that today.

## Build, test, ship

```bash
pip install -e ".[dev]"
pytest
python -m build
```

## License

MIT. See `LICENSE`.

## Author

Built by Ryan Hammer ([NoBanks Nearby](https://github.com/NoBanks)). One of 20+ production MCP servers shipped to github.com/NoBanks covering field service, commerce, communications, healthcare, dispatching, AI inference, life sciences, HR, and CRM.
