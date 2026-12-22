"""Sidebar Links: sidebar entries that open a Home Assistant path or a web page."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import async_register_built_in_panel, async_remove_panel
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.panel_custom import async_register_panel
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_ICON,
    CONF_REQUIRE_ADMIN,
    CONF_TARGET,
    DOMAIN,
    MODULE_URL,
    WEBCOMPONENT_NAME,
)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type SidebarLinksConfigEntry = ConfigEntry[list[str]]


def panel_url_path(subentry_id: str) -> str:
    """Return the sidebar URL path for a link subentry."""
    return f"sidebar-link-{subentry_id.lower()}"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the redirect panel's JS module."""
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                MODULE_URL,
                str(Path(__file__).parent / "frontend" / f"{WEBCOMPONENT_NAME}.js"),
                cache_headers=False,
            )
        ]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SidebarLinksConfigEntry) -> bool:
    """Register a sidebar panel for each link."""
    # Kept on the entry so unload removes exactly what was registered, even after
    # a subentry has been deleted.
    entry.runtime_data = []
    for subentry in entry.subentries.values():
        url_path = panel_url_path(subentry.subentry_id)
        target = subentry.data[CONF_TARGET]
        # Links saved before the admin-only option existed have no require_admin.
        require_admin = subentry.data.get(CONF_REQUIRE_ADMIN, False)
        if target.startswith("/"):
            await async_register_panel(
                hass,
                frontend_url_path=url_path,
                webcomponent_name=WEBCOMPONENT_NAME,
                sidebar_title=subentry.title,
                sidebar_icon=subentry.data[CONF_ICON],
                module_url=MODULE_URL,
                config={CONF_TARGET: target},
                require_admin=require_admin,
            )
        else:
            # The frontend's own webpage panel, as the old panel_iframe used.
            async_register_built_in_panel(
                hass,
                "iframe",
                sidebar_title=subentry.title,
                sidebar_icon=subentry.data[CONF_ICON],
                frontend_url_path=url_path,
                config={"url": target},
                require_admin=require_admin,
            )
        entry.runtime_data.append(url_path)

    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SidebarLinksConfigEntry) -> bool:
    """Remove the entry's sidebar panels."""
    for url_path in entry.runtime_data:
        async_remove_panel(hass, url_path, warn_if_unknown=False)
    return True


async def _async_reload(hass: HomeAssistant, entry: SidebarLinksConfigEntry) -> None:
    """Re-register panels after a link is added, edited, or removed."""
    await hass.config_entries.async_reload(entry.entry_id)
