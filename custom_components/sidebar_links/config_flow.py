"""Config flow for Sidebar Links."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import IconSelector, TextSelector

from .const import CONF_ICON, CONF_TARGET, CONF_TITLE, DOMAIN, SUBENTRY_TYPE_LINK

LINK_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_TITLE): TextSelector(),
        vol.Required(CONF_ICON, default="mdi:link"): IconSelector(),
        vol.Required(CONF_TARGET): TextSelector(),
    }
)


def _clean_link(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Strip the link's fields and validate them."""
    link = {**user_input}
    link[CONF_TITLE] = link[CONF_TITLE].strip()
    link[CONF_TARGET] = link[CONF_TARGET].strip()
    errors: dict[str, str] = {}
    if not link[CONF_TITLE]:
        errors[CONF_TITLE] = "title_required"
    # "//host" is protocol-relative, i.e. another site; replaceState can't go there.
    if not link[CONF_TARGET].startswith("/") or link[CONF_TARGET].startswith("//"):
        errors[CONF_TARGET] = "invalid_target"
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
            link, errors = _clean_link(user_input)
            if not errors:
                return self.async_create_entry(title=link.pop(CONF_TITLE), data=link)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(LINK_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit a link."""
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            link, errors = _clean_link(user_input)
            if not errors:
                return self.async_update_and_abort(
                    self._get_entry(), subentry, title=link.pop(CONF_TITLE), data=link
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                LINK_SCHEMA, user_input or {CONF_TITLE: subentry.title, **subentry.data}
            ),
            errors=errors,
        )
