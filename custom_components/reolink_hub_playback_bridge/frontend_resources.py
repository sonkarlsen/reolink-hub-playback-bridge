"""Serve and auto-register the companion Lovelace card.

The card ships inside the integration (custom_components/<domain>/frontend/),
so HACS installs it together with the backend - HACS only copies
custom_components/ for integrations, never www/. It's served from a static
path the integration registers itself, and the card loads mpegts.js from the
same folder on demand, so only one Lovelace resource is needed.

Registering the resource only works when dashboards are in storage mode (the
default) - YAML-mode dashboards have no writable resource collection, so those
users add it by hand (see the README). Older installs of this project served
both files from /local/reolink-hub-playback-bridge/; those entries are removed
so the card isn't loaded twice.
"""

import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import (
    CONF_RESOURCE_TYPE_WS,
    LOVELACE_DATA,
    MODE_STORAGE,
)
from homeassistant.const import CONF_ID, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

FRONTEND_URL = f"/{DOMAIN}/frontend"
CARD_FILE = "reolink-hub-playback-bridge-card.js"
_LEGACY_BASE_PATH = "/local/reolink-hub-playback-bridge/"
_LEGACY_DIR = "www/reolink-hub-playback-bridge"
_SHIM_MARKER = "// reolink-hub-playback-bridge: forwards to the integration's card"


def _write_legacy_shim(config_dir: str, version: str) -> bool:
    """Point an old www/ copy of the card at the integration's own card.

    Older installs copied the card to www/reolink-hub-playback-bridge/. If a
    dashboard still loads that copy (YAML-mode resources, or a resource entry
    that couldn't be removed), it defines the card element first and the new
    card is silently never used. Replacing the old file with a one-line import
    of the new card fixes that wherever it's referenced. The original file is
    kept next to it as .bak.
    """
    legacy = Path(config_dir) / _LEGACY_DIR / CARD_FILE
    if not legacy.is_file():
        return False
    content = legacy.read_text(encoding="utf-8", errors="ignore")
    target = f"{FRONTEND_URL}/{CARD_FILE}?v={version}"
    shim = f'{_SHIM_MARKER}\nimport "{target}";\n'
    if content == shim:
        return False
    if not content.startswith(_SHIM_MARKER):
        legacy.with_suffix(".js.bak").write_text(content, encoding="utf-8")
    legacy.write_text(shim, encoding="utf-8")
    return True


async def async_migrate_legacy_card(hass: HomeAssistant) -> None:
    """Replace an old www/ copy of the card with a forwarding shim."""
    try:
        integration = await async_get_integration(hass, DOMAIN)
        version = integration.version or "0"
        changed = await hass.async_add_executor_job(
            _write_legacy_shim, hass.config.config_dir, version
        )
        if changed:
            _LOGGER.info(
                "Replaced the old card in %s with a forwarder to %s/%s",
                _LEGACY_DIR,
                FRONTEND_URL,
                CARD_FILE,
            )
    except Exception:  # noqa: BLE001 - cosmetic, must never break entry setup
        _LOGGER.warning("Could not update the old card in %s", _LEGACY_DIR)


async def async_register_static_path(hass: HomeAssistant) -> None:
    """Serve the frontend folder at FRONTEND_URL."""
    path = str(Path(__file__).parent / "frontend")
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, path, cache_headers=False)]
    )


async def async_register_lovelace_resources(hass: HomeAssistant) -> None:
    """Add or update the card's resource in the storage resources collection.

    Best-effort: any failure is logged and otherwise ignored - a missing
    Lovelace resource never breaks the integration itself, and the README
    documents the manual fallback.
    """
    try:
        lovelace_data = hass.data.get(LOVELACE_DATA)
        if lovelace_data is None or lovelace_data.resource_mode != MODE_STORAGE:
            _LOGGER.debug(
                "Skipping automatic Lovelace resource registration (dashboards "
                "aren't in storage mode); add %s/%s manually - see the README",
                FRONTEND_URL,
                CARD_FILE,
            )
            return

        resources = lovelace_data.resources
        await resources.async_get_info()  # ensures the storage collection is loaded

        integration = await async_get_integration(hass, DOMAIN)
        version = integration.version or "0"
        base_url = f"{FRONTEND_URL}/{CARD_FILE}"
        url = f"{base_url}?v={version}"

        current = None
        for item in list(resources.async_items()):
            item_url = item[CONF_URL].split("?", 1)[0]
            if item_url.startswith(_LEGACY_BASE_PATH):
                await resources.async_delete_item(item[CONF_ID])
            elif item_url == base_url:
                current = item

        if current is None:
            await resources.async_create_item(
                {CONF_RESOURCE_TYPE_WS: "module", CONF_URL: url}
            )
        elif current[CONF_URL] != url:
            await resources.async_update_item(current[CONF_ID], {CONF_URL: url})
    except Exception:  # noqa: BLE001 - cosmetic, must never break entry setup
        _LOGGER.warning(
            "Could not auto-register the Lovelace resource for the Reolink Hub "
            "Playback Bridge card; add %s/%s manually - see the README",
            FRONTEND_URL,
            CARD_FILE,
            exc_info=True,
        )
