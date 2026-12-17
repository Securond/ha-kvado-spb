"""Data update coordinator for the KVADO SPb integration."""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import KvadoApiClient, KvadoAuthError, KvadoError, KvadoLkClient
from .lk_parse import parse_ads_list, parse_analysis
from .const import DEFAULT_UPDATE_INTERVAL, DOMAIN, METER_TYPES, UNIT_MAP

_LOGGER = logging.getLogger(__name__)

_NUMBER_RE = re.compile(r"-?\d[\d\s]*(?:[.,]\d+)?")
_PREV_RE = re.compile(r":\s*(-?\d[\d\s]*(?:[.,]\d+)?)")


def _to_float(value: str | int | float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = _NUMBER_RE.search(str(value))
    if not match:
        return None
    text = match.group(0).replace(" ", "").replace("\u00a0", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def _parse_meter_value(item: dict[str, Any]) -> tuple[float | None, bool]:
    """Return (value, submitted_in_current_period)."""
    value = _to_float(item.get("value"))
    if value is not None:
        return value, True
    details = str(item.get("details") or "")
    match = _PREV_RE.search(details)
    if match:
        return _to_float(match.group(1)), False
    return None, False


def _meter_name(meter: dict[str, Any], item: dict[str, Any]) -> str:
    type_key = str(meter.get("type") or "")
    type_name = METER_TYPES.get(type_key, (type_key or "Счётчик", None))[0]
    number = str(meter.get("number") or "").strip()
    title = str(item.get("title") or "").strip()
    parts = [type_name]
    if number:
        parts.append(number)
    name = " ".join(parts)
    if title:
        name = f"{name} · {title}"
    return name


def _parse_receipts(receipts: dict[str, Any], year: int | None = None) -> list[dict[str, Any]]:
    """Turn the API receipts payload into a flat month table."""
    rows: list[dict[str, Any]] = []
    for receipt in receipts.get("receipts") or []:
        row: dict[str, Any] = {"month": None, "month_num": None, "year": year, "status": None, "status_text": None, "alerts": receipt.get("alerts") or []}
        for item in receipt.get("summary") or []:
            kind = item.get("type")
            if kind == "month":
                row["month"] = item.get("title")
                row["month_num"] = item.get("value")
            elif kind == "pay_status":
                row["status"] = item.get("status")
                row["status_text"] = item.get("value")
            elif kind in ("accruals", "penalty", "paid", "pay_amount"):
                row[kind] = _to_float(item.get("value"))
                row[f"{kind}_text"] = item.get("value")
            elif kind == "date_to_pay":
                row["date_to_pay"] = item.get("value")
        if row.get("month"):
            rows.append(row)
    return rows


class KvadoCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch balances, meter readings and receipts for selected accounts."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        client: KvadoApiClient,
        accounts: list[dict[str, Any]],
        selected_accounts: list[str],
        options: dict[str, Any] | None = None,
        lk_client: KvadoLkClient | None = None,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=DEFAULT_UPDATE_INTERVAL,
        )
        self.client = client
        self.accounts = accounts
        self.selected_accounts = [str(a) for a in selected_accounts]
        self.options = options or {}
        self.lk_client = lk_client
        self._analysis_cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._ads_cache: tuple[float, dict[str, Any]] | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        result: dict[str, Any] = {"accounts": {}}
        year = datetime.now().year
        try:
            for account in self.accounts:
                account_id = str(account["ID"])
                if account_id not in self.selected_accounts:
                    continue
                org_id = str(account["organizationID"])

                receipts = await self.client.async_get_receipts(
                    account_id, org_id, year
                )
                info = receipts.get("info") or {}
                balance_info = info.get("total_pay_amount") or {}
                balance = _to_float(balance_info.get("value"))

                meters_raw = await self.client.async_get_meters(account_id, org_id)
                meters: list[dict[str, Any]] = []
                for meter in meters_raw:
                    meter_id = str(meter.get("ID"))
                    unit = UNIT_MAP.get(str(meter.get("unit") or ""), meter.get("unit"))
                    for item in meter.get("values") or [{}]:
                        value, submitted = _parse_meter_value(item)
                        meters.append(
                            {
                                "key": f"{meter_id}_{item.get('systemCatalogBetID', 1)}",
                                "meter_id": meter_id,
                                "bet_id": item.get("systemCatalogBetID", 1),
                                "name": _meter_name(meter, item),
                                "unit": unit,
                                "value": value,
                                "submitted": submitted,
                                "details": item.get("details"),
                                "type": meter.get("type"),
                            }
                        )

                receipt_rows = _parse_receipts(receipts, year)
                last_payment = next(
                    (r for r in receipt_rows if r.get("paid")), None
                )
                alerts: list[Any] = []
                for alert in info.get("alerts") or []:
                    alerts.append(alert)
                for row in receipt_rows:
                    for alert in row.get("alerts") or []:
                        alerts.append(alert)

                analysis = None
                if self.lk_client is not None:
                    cache_key = f"{account_id}:{year}"
                    cached = self._analysis_cache.get(cache_key)
                    if cached and time.time() - cached[0] < 6 * 3600:
                        analysis = cached[1]
                    else:
                        try:
                            page = await self.lk_client.async_get_page(
                                "/analysis", {"year": str(year)}
                            )
                            analysis = parse_analysis(page)
                            self._analysis_cache[cache_key] = (time.time(), analysis)
                        except Exception as err:  # noqa: BLE001
                            _LOGGER.warning("KVADO analysis fetch failed: %s", err)
                            analysis = cached[1] if cached else None

                ads = None
                if self.lk_client is not None:
                    if self._ads_cache and time.time() - self._ads_cache[0] < 6 * 3600:
                        ads = self._ads_cache[1]
                    else:
                        try:
                            ads_page = await self.lk_client.async_get_page("/ads/index")
                            ads = parse_ads_list(ads_page)
                            self._ads_cache = (time.time(), ads)
                        except Exception as err:  # noqa: BLE001
                            _LOGGER.warning("KVADO ads fetch failed: %s", err)
                            ads = self._ads_cache[1] if self._ads_cache else None

                result["accounts"][account_id] = {
                    "analysis": analysis,
                    "ads": ads,
                    "balance": balance,
                    "balance_title": balance_info.get("title"),
                    "meters": meters,
                    "receipts": receipt_rows,
                    "last_payment": (last_payment or {}).get("paid"),
                    "last_payment_month": (last_payment or {}).get("month"),
                    "alerts": alerts,
                }
            return result
        except KvadoAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except KvadoError as err:
            raise UpdateFailed(str(err)) from err
