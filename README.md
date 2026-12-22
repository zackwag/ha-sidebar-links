# Sidebar Links

Adds Home Assistant sidebar entries, configured entirely from the UI, that open any page in Home Assistant, such as `/config/logs` or `/config/automation/dashboard`, or an external web page.

Path links register a panel through `panel_custom`, the same core API a YAML `panel_custom:` block uses. Web page links use Home Assistant's own web page panel. Nothing patches the frontend.

## Installation

1. In the Marketplace (HACS), add this repository as a custom repository of type **Integration** and download **Sidebar Links**.
1. Restart Home Assistant.
1. Go to **Settings → Devices & services → Add integration** and pick **Sidebar Links**.

## Adding links

Open the **Sidebar Links** integration and select **Add link**. Each link has:

- **Title**: the text shown in the sidebar.
- **Icon**: any `mdi:` icon.
- **Path or URL**: a Home Assistant path that starts with `/`, e.g. `/config/logs`, or a web page URL that starts with `http://` or `https://`.
- **Admins only**: hides the link from users who aren't administrators. It's always on for pages only administrators can open, such as anything under `/config`: a link added to one is saved as admin-only, and editing it shows the toggle checked and locked.

Edit or delete a link from the same page. To reorder or hide links, long-press the **Home Assistant** title at the top of the sidebar.

Web pages open inside Home Assistant, so the site has to allow being embedded in a frame. If Home Assistant is served over `https://`, the page must be too, or the browser blocks it.
