"""Tests for panel registration."""

from __future__ import annotations

from homeassistant.components.frontend import DATA_PANELS
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sidebar_links import panel_url_path
from custom_components.sidebar_links.const import DOMAIN, MODULE_URL, SUBENTRY_TYPE_LINK


def _link(title: str, target: str, icon: str = "mdi:link", **extra: bool) -> ConfigSubentryData:
    return ConfigSubentryData(
        data={"icon": icon, "target": target, **extra},
        subentry_type=SUBENTRY_TYPE_LINK,
        title=title,
        unique_id=None,
    )


async def _setup(hass: HomeAssistant, *links: ConfigSubentryData) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Sidebar Links", subentries_data=links)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _panels(hass: HomeAssistant) -> dict:
    return {
        path: panel
        for path, panel in hass.data.get(DATA_PANELS, {}).items()
        if path.startswith("sidebar-link-")
    }


async def test_setup_registers_panel_per_link(hass: HomeAssistant, stub_dependencies) -> None:
    entry = await _setup(
        hass,
        _link("Logs", "/config/logs", "mdi:file-document-outline"),
        _link("Tools", "/config/tools"),
    )

    stub_dependencies.async_register_static_paths.assert_awaited_once()
    assert (
        stub_dependencies.async_register_static_paths.await_args.args[0][0].url_path == MODULE_URL
    )

    panels = _panels(hass)
    assert len(panels) == 2
    logs_id = next(s.subentry_id for s in entry.subentries.values() if s.title == "Logs")
    logs = panels[panel_url_path(logs_id)]
    assert logs.sidebar_title == "Logs"
    assert logs.sidebar_icon == "mdi:file-document-outline"
    assert logs.config["target"] == "/config/logs"
    assert logs.config["_panel_custom"]["module_url"] == MODULE_URL
    assert logs.config["_panel_custom"]["name"] == "sidebar-links-redirect"
    # Links saved before require_admin existed stay visible to everyone.
    assert logs.require_admin is False


async def test_webpage_link_registers_iframe_panel(hass: HomeAssistant) -> None:
    entry = await _setup(hass, _link("Proxmox", "https://pve.example.com:8006", "mdi:server"))
    subentry_id = next(iter(entry.subentries))

    panel = _panels(hass)[panel_url_path(subentry_id)]
    assert panel.component_name == "iframe"
    assert panel.config == {"url": "https://pve.example.com:8006"}
    assert panel.sidebar_title == "Proxmox"
    assert panel.sidebar_icon == "mdi:server"


async def test_require_admin_applies_to_both_panel_types(hass: HomeAssistant) -> None:
    await _setup(
        hass,
        _link("Logs", "/config/logs", require_admin=True),
        _link("Proxmox", "https://pve.example.com", require_admin=True),
        _link("Tools", "/config/tools", require_admin=False),
    )

    admin = {p.sidebar_title: p.require_admin for p in _panels(hass).values()}
    assert admin == {"Logs": True, "Proxmox": True, "Tools": False}


async def test_unload_removes_panels(hass: HomeAssistant) -> None:
    entry = await _setup(hass, _link("Logs", "/config/logs"))

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert _panels(hass) == {}


async def test_removing_subentry_removes_its_panel(hass: HomeAssistant) -> None:
    entry = await _setup(hass, _link("Logs", "/config/logs"), _link("Tools", "/config/tools"))
    logs_id = next(s.subentry_id for s in entry.subentries.values() if s.title == "Logs")

    hass.config_entries.async_remove_subentry(entry, logs_id)
    await hass.async_block_till_done()

    panels = _panels(hass)
    assert panel_url_path(logs_id) not in panels
    assert [p.sidebar_title for p in panels.values()] == ["Tools"]


async def test_editing_subentry_updates_panel(hass: HomeAssistant) -> None:
    entry = await _setup(hass, _link("Logs", "/config/logs"))
    subentry = next(iter(entry.subentries.values()))

    hass.config_entries.async_update_subentry(
        entry, subentry, title="System Logs", data={"icon": "mdi:text", "target": "/config/logs/x"}
    )
    await hass.async_block_till_done()

    panel = _panels(hass)[panel_url_path(subentry.subentry_id)]
    assert panel.sidebar_title == "System Logs"
    assert panel.sidebar_icon == "mdi:text"
    assert panel.config["target"] == "/config/logs/x"
