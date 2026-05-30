"""HubSpot CRM v3 MCP Server."""

import json
import os
import asyncio
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import HubspotClient, HubspotAPIError
from .schemas import (
    ListContactsInput,
    SearchContactsInput,
    ListCompaniesInput,
    ListDealsInput,
    CreateContactInput,
)


APP_NAME = "hubspot-mcp"
server = Server(APP_NAME)


def _check_write_enabled() -> tuple[bool, str | None]:
    enabled = os.environ.get("HUBSPOT_ALLOW_WRITE", "false")
    if enabled.lower() != "true":
        return False, "write_actions_disabled"
    return True, None


def _build_list_params(limit: int | None, after: str | None, properties: list[str] | None) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if limit is not None:
        params["limit"] = limit
    if after is not None:
        params["after"] = after
    if properties is not None:
        params["properties"] = ",".join(properties)
    return params


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_contacts",
            description="List contacts in the HubSpot CRM v3. Paginated via limit + after cursor. Optionally specify properties array to control which contact properties come back.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                    "after": {"type": "string"},
                    "properties": {"type": "array", "items": {"type": "string"}}
                },
                "required": []
            }
        ),
        Tool(
            name="search_contacts",
            description="Run a HubSpot CRM v3 search across contacts with one or more filter rules AND'd together. Filters support EQ/NEQ/LT/LTE/GT/GTE/BETWEEN/IN/NOT_IN/HAS_PROPERTY/NOT_HAS_PROPERTY/CONTAINS_TOKEN/NOT_CONTAINS_TOKEN operators.",
            inputSchema={
                "type": "object",
                "properties": {
                    "filters": {
                        "type": "array",
                        "minItems": 1,
                        "items": {
                            "type": "object",
                            "properties": {
                                "propertyName": {"type": "string"},
                                "operator": {"type": "string", "enum": ["EQ", "NEQ", "LT", "LTE", "GT", "GTE", "BETWEEN", "IN", "NOT_IN", "HAS_PROPERTY", "NOT_HAS_PROPERTY", "CONTAINS_TOKEN", "NOT_CONTAINS_TOKEN"]},
                                "value": {"type": "string"},
                                "values": {"type": "array", "items": {"type": "string"}}
                            },
                            "required": ["propertyName", "operator"]
                        }
                    },
                    "properties": {"type": "array", "items": {"type": "string"}},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                    "after": {"type": "string"}
                },
                "required": ["filters"]
            }
        ),
        Tool(
            name="list_companies",
            description="List companies in the HubSpot CRM v3. Paginated, optional properties array.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                    "after": {"type": "string"},
                    "properties": {"type": "array", "items": {"type": "string"}}
                },
                "required": []
            }
        ),
        Tool(
            name="list_deals",
            description="List deals in the HubSpot CRM v3. Paginated, optional properties array.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                    "after": {"type": "string"},
                    "properties": {"type": "array", "items": {"type": "string"}}
                },
                "required": []
            }
        ),
        Tool(
            name="create_contact",
            description="Create a new contact in HubSpot. Gated by HUBSPOT_ALLOW_WRITE=true because contact creation can trigger downstream workflow automations, marketing emails, and sales-rep assignments.",
            inputSchema={
                "type": "object",
                "properties": {
                    "properties": {"type": "object", "description": "Contact properties (email canonical, firstname, lastname, phone, etc.)"}
                },
                "required": ["properties"]
            }
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    client = HubspotClient()
    try:
        if name == "list_contacts":
            validated = ListContactsInput(**arguments)
            params = _build_list_params(validated.limit, validated.after, validated.properties)
            result = await client.get("/crm/v3/objects/contacts", params=params or None)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "search_contacts":
            validated = SearchContactsInput(**arguments)
            filter_group = {"filters": [f.model_dump(exclude_none=True) for f in validated.filters]}
            body: dict[str, Any] = {"filterGroups": [filter_group]}
            if validated.properties is not None:
                body["properties"] = validated.properties
            if validated.limit is not None:
                body["limit"] = validated.limit
            if validated.after is not None:
                body["after"] = validated.after
            result = await client.post("/crm/v3/objects/contacts/search", body)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_companies":
            validated = ListCompaniesInput(**arguments)
            params = _build_list_params(validated.limit, validated.after, validated.properties)
            result = await client.get("/crm/v3/objects/companies", params=params or None)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_deals":
            validated = ListDealsInput(**arguments)
            params = _build_list_params(validated.limit, validated.after, validated.properties)
            result = await client.get("/crm/v3/objects/deals", params=params or None)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "create_contact":
            write_enabled, error = _check_write_enabled()
            if not write_enabled:
                return [TextContent(type="text", text=json.dumps({
                    "error": error,
                    "message": "HUBSPOT_ALLOW_WRITE must be set to 'true' to enable contact creation. Contact creates can trigger downstream marketing + sales automations.",
                }))]
            validated = CreateContactInput(**arguments)
            body = {"properties": validated.properties}
            result = await client.post("/crm/v3/objects/contacts", body)
            return [TextContent(type="text", text=json.dumps(result))]

        else:
            return [TextContent(type="text", text=json.dumps({"error": "unknown_tool", "name": name}))]

    except HubspotAPIError as e:
        return [TextContent(type="text", text=json.dumps({
            "error": "hubspot_api_error",
            "status_code": e.status_code,
            "message": e.message,
            "response_body": e.response_body,
        }))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "internal_error", "message": str(e)}))]
    finally:
        await client.close()


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def main_sync() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()
