"""KVADO SPb integration for Home Assistant."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryNotReady,
    ServiceValidationError,
)
from homeassistant.helpers import config_validation as cv

from .api import KvadoApiClient, KvadoAuthError, KvadoError, KvadoLkClient
from .const import (
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_SHOW_SIDEBAR,
    DOMAIN,
    PANEL_STATIC_URL,
    PANEL_URL,
)
from .coordinator import KvadoCoordinator
from .lk_parse import parse_ads_view

PLATFORMS = [Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type KvadoConfigEntry = ConfigEntry[KvadoCoordinator]

_STATIC_REGISTERED = "kvado_static_registered"

SERVICE_SEND_READINGS = "send_meter_readings"
SERVICE_DOWNLOAD_RECEIPT = "download_receipt"
DOWNLOAD_RECEIPT_SCHEMA = vol.Schema(
    {
        vol.Required("account_id"): cv.string,
        vol.Required("year"): vol.Coerce(int),
        vol.Required("month"): vol.Coerce(int),
    }
)
SEND_READINGS_SCHEMA = vol.Schema(
    {
        vol.Required("account_id"): cv.string,
        vol.Required("values"): vol.Schema({cv.string: vol.Coerce(float)}),
        vol.Optional("confirm", default=False): cv.boolean,
    }
)


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Serve the panel bundle and add it to the sidebar."""
    if not hass.data.get(_STATIC_REGISTERED):
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    PANEL_STATIC_URL,
                    str(Path(__file__).parent / "frontend"),
                    False,
                )
            ]
        )
        hass.data[_STATIC_REGISTERED] = True

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="kvado-panel",
        frontend_url_path=PANEL_URL,
        sidebar_title="КВАДО",
        sidebar_icon="mdi:receipt-text",
        module_url=f"{PANEL_STATIC_URL}/kvado-panel.js",
        embed_iframe=False,
        require_admin=False,
        config={},
    )


def _get_coordinator(hass: HomeAssistant) -> KvadoCoordinator | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        coordinator = getattr(entry, "runtime_data", None)
        if coordinator is not None:
            return coordinator
    return None


async def _async_handle_send_readings(call: ServiceCall) -> None:
    """Send meter readings to KVADO."""
    coordinator = _get_coordinator(call.hass)
    if coordinator is None:
        raise ServiceValidationError("Интеграция KVADO не загружена")

    account_id = str(call.data["account_id"])
    values: dict[str, float] = call.data["values"]
    confirm = bool(call.data.get("confirm", False))

    account = next(
        (a for a in coordinator.accounts if str(a["ID"]) == account_id), None
    )
    if account is None:
        raise ServiceValidationError(f"Лицевой счёт {account_id} не найден")

    account_data = (coordinator.data or {}).get("accounts", {}).get(account_id, {})
    meters_by_id = {m["meter_id"]: m for m in account_data.get("meters", [])}

    grouped: dict[str, list[dict[str, Any]]] = {}
    for key, value in values.items():
        meter_id, _, bet_id = key.partition(":")
        if meter_id not in meters_by_id:
            raise ServiceValidationError(f"Счётчик {key} не найден")
        try:
            bet = int(bet_id) if bet_id else int(meters_by_id[meter_id]["bet_id"])
        except (TypeError, ValueError) as err:
            raise ServiceValidationError(
                f"Неверный тариф у счётчика {key}"
            ) from err
        grouped.setdefault(meter_id, []).append(
            {"systemCatalogBetID": bet, "newValue": float(value)}
        )

    if not grouped:
        raise ServiceValidationError("Не переданы показания")

    payload = [{"ID": mid, "values": vals} for mid, vals in grouped.items()]
    try:
        await coordinator.client.async_send_meter_readings(
            account_id=account_id,
            organization_id=str(account["organizationID"]),
            meters=payload,
            confirm=confirm,
        )
    except KvadoAuthError as err:
        raise ServiceValidationError(str(err)) from err
    except KvadoError as err:
        raise ServiceValidationError(str(err)) from err

    await coordinator.async_request_refresh()


async def _async_handle_download_receipt(call: ServiceCall) -> dict[str, Any]:
    """Download a receipt PDF to config/www/kvado and return its URL."""
    entry = next(iter(call.hass.config_entries.async_entries(DOMAIN)), None)
    coordinator = _get_coordinator(call.hass)
    if entry is None or coordinator is None:
        raise ServiceValidationError("Интеграция KVADO не загружена")

    account_id = str(call.data["account_id"])
    year = int(call.data["year"])
    month = int(call.data["month"])
    account = next(
        (a for a in coordinator.accounts if str(a["ID"]) == account_id), None
    )
    if account is None:
        raise ServiceValidationError(f"Лицевой счёт {account_id} не найден")

    lk = KvadoLkClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
    try:
        pdf = await lk.async_get_receipt_pdf(
            year, str(account["organizationID"]), account_id, month
        )
    except KvadoAuthError as err:
        raise ServiceValidationError(str(err)) from err
    except KvadoError as err:
        raise ServiceValidationError(str(err)) from err

    folder = Path(call.hass.config.path("www", "kvado"))
    filename = f"kvado_{account_id}_{year}_{month:02d}.pdf"
    target = folder / filename
    await call.hass.async_add_executor_job(
        lambda: (folder.mkdir(parents=True, exist_ok=True), target.write_bytes(pdf))
    )
    return {"url": f"/local/kvado/{filename}", "size": len(pdf)}


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register integration services once."""
    if not hass.services.has_service(DOMAIN, SERVICE_SEND_READINGS):

        async def _handle(call: ServiceCall) -> None:
            await _async_handle_send_readings(call)

        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND_READINGS,
            _handle,
            schema=SEND_READINGS_SCHEMA,
        )
    if not hass.services.has_service(DOMAIN, "get_announcement"):
        async def _handle_announcement(call: ServiceCall) -> dict[str, Any]:
            entry = next(iter(call.hass.config_entries.async_entries(DOMAIN)), None)
            if entry is None:
                raise ServiceValidationError("Интеграция KVADO не загружена")
            ad_id = str(call.data["id"])
            lk = KvadoLkClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
            try:
                page = await lk.async_get_page(f"/ads/view/{ad_id}")
            except KvadoAuthError as err:
                raise ServiceValidationError(str(err)) from err
            except KvadoError as err:
                raise ServiceValidationError(str(err)) from err
            return parse_ads_view(page)

        hass.services.async_register(
            DOMAIN,
            "get_announcement",
            _handle_announcement,
            schema=vol.Schema({vol.Required("id"): cv.string}),
            supports_response=SupportsResponse.OPTIONAL,
        )
    if not hass.services.has_service(DOMAIN, SERVICE_DOWNLOAD_RECEIPT):

        async def _handle_receipt(call: ServiceCall) -> dict[str, Any]:
            return await _async_handle_download_receipt(call)

        hass.services.async_register(
            DOMAIN,
            SERVICE_DOWNLOAD_RECEIPT,
            _handle_receipt,
            schema=DOWNLOAD_RECEIPT_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: KvadoConfigEntry) -> bool:
    """Set up KVADO SPb from a config entry."""
    client = KvadoApiClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
    try:
        await client.async_authenticate()
        accounts = await client.async_get_accounts()
    except KvadoAuthError as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except KvadoError as err:
        raise ConfigEntryNotReady(str(err)) from err

    selected = entry.options.get("accounts", entry.data.get("accounts", []))
    lk_client = KvadoLkClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
    coordinator = KvadoCoordinator(
        hass, client, accounts, selected, dict(entry.options), lk_client
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    if entry.options.get(CONF_SHOW_SIDEBAR, True):
        await _async_register_panel(hass)
    else:
        frontend.async_remove_panel(hass, PANEL_URL)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: KvadoConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        frontend.async_remove_panel(hass, PANEL_URL)
    return unloaded


async def _async_update_listener(hass: HomeAssistant, entry: KvadoConfigEntry) -> None:
    """Reload the entry when its options change."""
    hass.config_entries.async_schedule_reload(entry.entry_id)
