"""Tests for the config and link subentry flows."""

from __future__ import annotations

import pytest
from homeassistant import config_entries
from homeassistant.components.frontend import async_register_built_in_panel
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


def _register_panels(hass: HomeAssistant) -> None:
    async_register_built_in_panel(hass, "config", require_admin=True)
    async_register_built_in_panel(hass, "lovelace", frontend_url_path="lovelace")


def _admin_field(result) -> tuple[bool, object]:
    """Return the admin toggle's read_only flag and suggested value."""
    [key] = [k for k in result["data_schema"].schema if k == "require_admin"]
    read_only = result["data_schema"].schema[key].config.get("read_only", False)
    return read_only, (key.description or {}).get("suggested_value")


@pytest.mark.parametrize(
    ("target", "require_admin"),
    [
        ("/config/logs", True),
        ("/config", True),
        ("/lovelace/0", False),
        ("/not-a-panel", False),
        ("https://example.com", False),
    ],
)
async def test_add_link_forces_admin_for_admin_pages(
    hass: HomeAssistant, target: str, require_admin: bool
) -> None:
    _register_panels(hass)
    entry = await _entry(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_LINK), context={"source": config_entries.SOURCE_USER}
    )
    assert _admin_field(result)[0] is False

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"title": "Link", "icon": "mdi:link", "target": target, "require_admin": False},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert next(iter(entry.subentries.values())).data["require_admin"] is require_admin


async def test_reconfigure_locks_admin_toggle_for_admin_page(hass: HomeAssistant) -> None:
    _register_panels(hass)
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
    assert _admin_field(result) == (True, True)

    # The frontend leaves read-only fields out of what it submits.
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"title": "Logs", "icon": "mdi:text", "target": "/config/logs"}
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.subentries[subentry_id].data["require_admin"] is True


async def test_reconfigure_leaves_admin_toggle_editable_elsewhere(hass: HomeAssistant) -> None:
    _register_panels(hass)
    entry = await _entry(
        hass,
        ConfigSubentryData(
            data={"icon": "mdi:view-dashboard", "target": "/lovelace/0", "require_admin": True},
            subentry_type=SUBENTRY_TYPE_LINK,
            title="Home",
            unique_id=None,
        ),
    )
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_LINK),
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "subentry_id": next(iter(entry.subentries)),
        },
    )
    assert _admin_field(result) == (False, True)
