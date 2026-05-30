"""Pydantic v2 schemas for HubSpot MCP server."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field


class ListContactsInput(BaseModel):
    """Input schema for list_contacts tool."""

    limit: Annotated[int | None, Field(default=None, ge=1, le=100, description="Page size, max 100")]
    after: Annotated[str | None, Field(default=None, description="Pagination cursor returned from a prior call")]
    properties: Annotated[list[str] | None, Field(default=None, description="Optional list of contact properties to include in the response")]

    model_config = {"extra": "forbid"}


class SearchContactsFilter(BaseModel):
    """A single filter in a HubSpot CRM search request."""

    propertyName: Annotated[str, Field(min_length=1, description="HubSpot property to filter on (e.g. 'email', 'firstname', 'lifecyclestage')")]
    operator: Annotated[
        Literal["EQ", "NEQ", "LT", "LTE", "GT", "GTE", "BETWEEN", "IN", "NOT_IN", "HAS_PROPERTY", "NOT_HAS_PROPERTY", "CONTAINS_TOKEN", "NOT_CONTAINS_TOKEN"],
        Field(description="Comparison operator"),
    ]
    value: Annotated[str | None, Field(default=None, description="Single-value comparator")]
    values: Annotated[list[str] | None, Field(default=None, description="Multi-value comparator (for IN / NOT_IN / BETWEEN)")]

    model_config = {"extra": "forbid"}


class SearchContactsInput(BaseModel):
    """Input schema for search_contacts tool."""

    filters: Annotated[list[SearchContactsFilter], Field(min_length=1, description="One or more filters AND'd together")]
    properties: Annotated[list[str] | None, Field(default=None, description="Optional list of contact properties to return")]
    limit: Annotated[int | None, Field(default=None, ge=1, le=100)]
    after: Annotated[str | None, Field(default=None, description="Pagination cursor")]

    model_config = {"extra": "forbid"}


class ListCompaniesInput(BaseModel):
    """Input schema for list_companies tool."""

    limit: Annotated[int | None, Field(default=None, ge=1, le=100)]
    after: Annotated[str | None, Field(default=None)]
    properties: Annotated[list[str] | None, Field(default=None)]

    model_config = {"extra": "forbid"}


class ListDealsInput(BaseModel):
    """Input schema for list_deals tool."""

    limit: Annotated[int | None, Field(default=None, ge=1, le=100)]
    after: Annotated[str | None, Field(default=None)]
    properties: Annotated[list[str] | None, Field(default=None)]

    model_config = {"extra": "forbid"}


class CreateContactInput(BaseModel):
    """Input schema for create_contact tool. Gated by HUBSPOT_ALLOW_WRITE."""

    properties: Annotated[dict[str, Any], Field(description="Contact properties (email is the canonical identifier; firstname, lastname, phone, etc.)")]

    model_config = {"extra": "forbid"}
