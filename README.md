# Sidebar Links

Adds Home Assistant sidebar entries that open any page in Home Assistant, such as `/config/logs` or `/config/automation/dashboard`, configured entirely from the UI.

Each link registers a panel through `panel_custom`, the same core API a YAML `panel_custom:` block uses, so nothing patches the frontend.

## Installation

1. In the Marketplace (HACS), add this repository as a custom repository of type **Integration** and download **Sidebar Links**.
1. Restart Home Assistant.
1. Go to **Settings → Devices & services → Add integration** and pick **Sidebar Links**.

## Adding links

Open the **Sidebar Links** integration and select **Add link**. Each link has:

- **Title**: the text shown in the sidebar.
- **Icon**: any `mdi:` icon.
- **Path**: a Home Assistant path that starts with `/`, e.g. `/config/logs`.

Edit or delete a link from the same page. To reorder or hide links, long-press the **Home Assistant** title at the top of the sidebar.

External sites aren't supported. Use a **Webpage** dashboard for those.

## Migrating from a `panel_custom` redirect

If you use the common `panel-redirect.js` YAML approach, add the same links here, then remove the `panel_custom:` entries from your configuration and the JS file from `www/`, and restart.
