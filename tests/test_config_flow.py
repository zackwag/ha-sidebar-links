"""Tests for the config and link subentry flows."""

from __future__ import annotations

import pytest
from homeassistant import config_entries
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sidebar_links.const import DOMAIN, SUBENTRY_TYPE_LINK


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Sidebar Links"


async def test_only_one_entry(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def _entry(hass: HomeAssistant, *links: ConfigSubentryData) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, subentries_data=links)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_add_link(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_LINK), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"title": " Logs ", "icon": "mdi:text", "target": " /config/logs "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Logs"
    assert dict(subentry.data) == {
        "icon": "mdi:text",
        "target": "/config/logs",
        "require_admin": False,
    }


async def test_add_webpage_link_admin_only(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_LINK), context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "title": "Proxmox",
            "icon": "mdi:server",
            "target": "https://pve.example.com:8006",
            "require_admin": True,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert dict(subentry.data) == {
        "icon": "mdi:server",
        "target": "https://pve.example.com:8006",
        "require_admin": True,
    }


@pytest.mark.parametrize(
    ("user_input", "errors"),
    [
        *(
            ({"title": "Logs", "icon": "mdi:text", "target": target}, {"target": "invalid_target"})
            for target in (
                "config/logs",
                "//example.com/x",
                "https://",
                "ftp://example.com",
                "javascript:alert(1)",
            )
        ),
        (
            {"title": "  ", "icon": "mdi:text", "target": "/config/logs"},
            {"title": "title_required"},
        ),
    ],
)
async def test_add_link_rejects_bad_input(hass: HomeAssistant, user_input, errors) -> None:
    entry = await _entry(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_LINK), context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], user_input)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors
    assert not entry.subentries


async def test_reconfigure_link(hass: HomeAssistant) -> None:
    entry = await _entry(
        hass,
        ConfigSubentryData(
            data={"icon": "mdi:text", "target": "/config/logs"},
            subentry_type=SUBENTRY_TYPE_LINK,
            title="Logs",
            unique_id=None,
        ),
    )
    subentry_id = next(iter(entry.subentries))
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_LINK),
        context={"source": config_entries.SOURCE_RECONFIGURE, "subentry_id": subentry_id},
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"title": "Tools", "icon": "mdi:hammer", "target": "/config/tools", "require_admin": True},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    subentry = entry.subentries[subentry_id]
    assert subentry.title == "Tools"
    assert dict(subentry.data) == {
        "icon": "mdi:hammer",
        "target": "/config/tools",
        "require_admin": True,
    }
