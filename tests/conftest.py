"""Shared fixtures for Sidebar Links tests."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load custom_components/."""


@pytest.fixture(autouse=True)
def stub_dependencies(hass: HomeAssistant) -> MagicMock:
    """Mark frontend/http/panel_custom as loaded; the test env has no frontend build."""
    hass.config.components.update({"frontend", "http", "panel_custom"})
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    return hass.http
