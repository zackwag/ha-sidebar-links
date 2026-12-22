# AGENTS.md

## Project overview

Home Assistant custom integration (HACS) that adds UI-configured sidebar links to Home Assistant paths and external web pages. Python on the Home Assistant custom component framework, plus one small JS web component. No runtime dependencies.

## How it works

- One config entry (`single_config_entry`); each sidebar link is a `link` config subentry with `icon`, `target` and `require_admin` in its data and the sidebar title as its subentry title.
- `async_setup` serves `custom_components/sidebar_links/frontend/sidebar-links-redirect.js` at `/sidebar_links/sidebar-links-redirect.js`.
- `async_setup_entry` registers one panel per subentry at `sidebar-link-<subentry id>`, with the subentry's `require_admin`. A target starting with `/` gets a `panel_custom` panel whose web component navigates there with `history.replaceState` and a `location-changed` event. An `http(s)://` target gets the frontend's built-in `iframe` panel (`config: {url}`), which handles URL sanitizing and mixed-content errors itself.
- Any subentry change fires the entry's update listener, which reloads the entry. `runtime_data` lists the panels the entry registered, so unload removes exactly those, including the panel of a subentry that was just deleted.
- The config flow only accepts a path starting with `/` (not `//`, which is another origin that `replaceState` can't reach) or an `http`/`https` URL with a host.
- Links saved before `require_admin` existed don't have it; setup reads it with a `False` default.
- `require_admin` is forced on when the path's first segment is a panel registered with `require_admin` (looked up in `hass.data[DATA_PANELS]`, so `/config/...`, `/marketplace` and admin-only apps are covered without a hardcoded list). The reconfigure form shows the toggle checked with `read_only`; the frontend doesn't submit read-only fields, so `_clean_link` sets the value rather than trusting the form.

## Setup

```sh
pip install -r requirements_test.txt
```

## Test

```sh
pytest
ruff format --check .
ruff check .
```

Tests use `pytest-homeassistant-custom-component`. The test environment has no frontend build, so `tests/conftest.py` marks `frontend`, `http` and `panel_custom` as loaded and mocks `hass.http`; panels are asserted through `hass.data[DATA_PANELS]`.

`habluetooth` is pinned in `requirements_test.txt` to Home Assistant's own constraint, because the test plugin patches an API newer versions dropped. Bump it together with Home Assistant.

CI also runs hassfest and HACS validation (`.github/workflows/validate.yml`).

## Repository structure

- `custom_components/sidebar_links/`: the integration (config flow, panel registration, `frontend/` web component, `strings.json` and `translations/en.json`, kept in sync)
- `tests/`: pytest suite
- `scripts/configure-repo.sh`: repo settings script from `zackwag/repo-template`
- `hacs.json`: HACS metadata

## Commit and PR conventions

- Conventional Commits for commit messages and PR titles, enforced in CI. PRs are squash-merged, so the PR title becomes the commit on `main`.
- Releases come from release-please, which also bumps `manifest.json`'s `version`. Don't hand-edit `CHANGELOG.md` or versions.
