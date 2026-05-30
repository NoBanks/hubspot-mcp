"""Smoke tests for hubspot-mcp."""

import os
from unittest.mock import patch

import pytest

from hubspot_mcp.schemas import (
    CreateContactInput,
    ListCompaniesInput,
    ListContactsInput,
    ListDealsInput,
    SearchContactsFilter,
    SearchContactsInput,
)
from hubspot_mcp.server import _build_list_params, _check_write_enabled, list_tools


@pytest.mark.asyncio
async def test_list_tools_registers_five_tools():
    tools = await list_tools()
    names = {t.name for t in tools}
    assert names == {
        "list_contacts",
        "search_contacts",
        "list_companies",
        "list_deals",
        "create_contact",
    }


def test_list_contacts_all_optional():
    inp = ListContactsInput()
    assert inp.limit is None
    assert inp.after is None
    assert inp.properties is None


def test_list_contacts_rejects_oversize_limit():
    with pytest.raises(Exception):
        ListContactsInput(limit=200)


def test_search_contacts_requires_filters():
    inp = SearchContactsInput(
        filters=[SearchContactsFilter(propertyName="email", operator="EQ", value="x@y.com")]
    )
    assert len(inp.filters) == 1


def test_search_contacts_rejects_empty_filters():
    with pytest.raises(Exception):
        SearchContactsInput(filters=[])


def test_search_contacts_filter_operators():
    inp = SearchContactsInput(
        filters=[
            SearchContactsFilter(propertyName="email", operator="EQ", value="x@y.com"),
            SearchContactsFilter(propertyName="lifecyclestage", operator="IN", values=["lead", "opportunity"]),
        ]
    )
    assert inp.filters[0].operator == "EQ"
    assert inp.filters[1].values == ["lead", "opportunity"]


def test_create_contact_requires_properties():
    inp = CreateContactInput(properties={"email": "x@y.com", "firstname": "Ryan"})
    assert inp.properties["email"] == "x@y.com"


def test_list_companies_all_optional():
    inp = ListCompaniesInput()
    assert inp.limit is None


def test_list_deals_all_optional():
    inp = ListDealsInput()
    assert inp.limit is None


def test_build_list_params_empty():
    assert _build_list_params(None, None, None) == {}


def test_build_list_params_with_all():
    params = _build_list_params(50, "cursor-abc", ["email", "firstname", "lastname"])
    assert params["limit"] == 50
    assert params["after"] == "cursor-abc"
    assert params["properties"] == "email,firstname,lastname"


def test_write_gate_disabled_by_default():
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("HUBSPOT_ALLOW_WRITE", None)
        enabled, err = _check_write_enabled()
        assert enabled is False
        assert err == "write_actions_disabled"


def test_write_gate_can_be_enabled():
    with patch.dict(os.environ, {"HUBSPOT_ALLOW_WRITE": "true"}, clear=False):
        enabled, err = _check_write_enabled()
        assert enabled is True
        assert err is None


def test_client_requires_token():
    from hubspot_mcp.client import HubspotClient

    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(ValueError, match="HUBSPOT_ACCESS_TOKEN"):
            HubspotClient()
