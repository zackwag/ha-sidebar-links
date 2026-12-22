"""Config flow for Sidebar Links."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import voluptuous as vol
from homeassistant.components.frontend import DATA_PANELS
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    BooleanSelectorConfig,
    IconSelector,
    TextSelector,
)

from .const import (
    CONF_ICON,
    CONF_REQUIRE_ADMIN,
    CONF_TARGET,
    CONF_TITLE,
    DOMAIN,
    SUBENTRY_TYPE_LINK,
)


def _link_schema(admin_page: bool) -> vol.Schema:
    """Link form; the admin toggle is locked on when the path is an admin-only page."""
    return vol.Schema(
        {
            vol.Required(CONF_TITLE): TextSelector(),
            vol.Required(CONF_ICON, default="mdi:link"): IconSelector(),
            vol.Required(CONF_TARGET): TextSelector(),
            vol.Required(CONF_REQUIRE_ADMIN, default=False): BooleanSelector(
                BooleanSelectorConfig(read_only=admin_page)
            ),
        }
    )


def _is_admin_page(hass: HomeAssistant, target: str | None) -> bool:
    """Whether the path opens a panel Home Assistant only shows to admins."""
    if not target or not target.startswith("/"):
        return False
    panel = hass.data.get(DATA_PANELS, {}).get(urlparse(target).path.split("/")[1])
    return panel is not None and panel.require_admin


def _show_link_form(
    flow: ConfigSubentryFlow, step_id: str, values: dict[str, Any] | None, errors: dict[str, str]
) -> SubentryFlowResult:
    """Show the link form for a step."""
    admin_page = _is_admin_page(flow.hass, (values or {}).get(CONF_TARGET))
    if admin_page:
        values = {**values, CONF_REQUIRE_ADMIN: True}
    return flow.async_show_form(
        step_id=step_id,
        data_schema=flow.add_suggested_values_to_schema(_link_schema(admin_page), values),
        errors=errors,
    )


def _clean_link(
    hass: HomeAssistant, user_input: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str]]:
    """Strip the link's fields and validate them."""
    link = {**user_input}
    link[CONF_TITLE] = link[CONF_TITLE].strip()
    link[CONF_TARGET] = link[CONF_TARGET].strip()
    errors: dict[str, str] = {}
    if not link[CONF_TITLE]:
        errors[CONF_TITLE] = "title_required"
    target = link[CONF_TARGET]
    # "//host" is protocol-relative: another site, which the redirect can't reach.
    is_path = target.startswith("/") and not target.startswith("//")
    url = urlparse(target)
    is_webpage = url.scheme in ("http", "https") and bool(url.netloc)
    if not (is_path or is_webpage):
        errors[CONF_TARGET] = "invalid_target"
    # The form doesn't submit a read-only toggle, so set it here.
    elif _is_admin_page(hass, target):
        link[CONF_REQUIRE_ADMIN] = True
    return link, errors


class SidebarLinksConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the Sidebar Links entry that holds the links."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Create the entry."""
        if user_input is not None:
            return self.async_create_entry(title="Sidebar Links", data={})
        return self.async_show_form(step_id="user")

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Each link is a subentry."""
        return {SUBENTRY_TYPE_LINK: LinkSubentryFlow}


class LinkSubentryFlow(ConfigSubentryFlow):
    """Add or edit one sidebar link."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Add a link."""
        errors: dict[str, str] = {}
        if user_input is not None:
            link, errors = _clean_link(self.hass, user_input)
            if not errors:
                return self.async_create_entry(title=link.pop(CONF_TITLE), data=link)
        return _show_link_form(self, "user", user_input, errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit a link."""
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            link, errors = _clean_link(self.hass, user_input)
            if not errors:
                return self.async_update_and_abort(
                    self._get_entry(), subentry, title=link.pop(CONF_TITLE), data=link
                )
        return _show_link_form(
            self, "reconfigure", user_input or {CONF_TITLE: subentry.title, **subentry.data}, errors
        )
