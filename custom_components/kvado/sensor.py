"""Sensor entities for the KVADO SPb integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, METER_TYPES
from .coordinator import KvadoCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create account and meter sensors."""
    coordinator: KvadoCoordinator = entry.runtime_data
    accounts_by_id = {str(a["ID"]): a for a in coordinator.accounts}

    entities: list[SensorEntity] = []
    for account_id in coordinator.selected_accounts:
        account = accounts_by_id.get(account_id)
        if not account:
            continue
        entities.append(KvadoBalanceSensor(coordinator, account))
        for meter in coordinator.data["accounts"].get(account_id, {}).get("meters", []):
            entities.append(KvadoMeterSensor(coordinator, account, meter))

    async_add_entities(entities)


def _device_info(account: dict[str, Any]) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"account_{account['ID']}")},
        name=f"КВАДО {account.get('account', '')}".strip(),
        manufacturer="КВАДО",
        model=str(account.get("organizationName") or "Лицевой счёт"),
        configuration_url="https://lk.kvado.ru",
    )


class KvadoBalanceSensor(CoordinatorEntity[KvadoCoordinator], SensorEntity):
    """Amount to pay for the account."""

    _attr_has_entity_name = True
    _attr_translation_key = "balance"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "RUB"
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:receipt-text"

    def __init__(self, coordinator: KvadoCoordinator, account: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._account_id = str(account["ID"])
        self._account = account
        self._attr_unique_id = f"{self._account_id}_balance"
        self._attr_device_info = _device_info(account)

    @property
    def native_value(self) -> float | None:
        data = (self.coordinator.data or {}).get("accounts", {}).get(self._account_id)
        return data.get("balance") if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = (self.coordinator.data or {}).get("accounts", {}).get(self._account_id, {})
        options = getattr(self.coordinator, "options", {}) or {}
        return {
            "account": self._account.get("account"),
            "account_id": self._account_id,
            "organization": self._account.get("organizationName"),
            "organization_id": str(self._account.get("organizationID", "")),
            "address": self._account.get("address"),
            "balance_label": data.get("balance_title"),
            "last_payment": data.get("last_payment"),
            "last_payment_month": data.get("last_payment_month"),
            "receipts": data.get("receipts", []),
            "alerts": data.get("alerts", []),
            "analysis": data.get("analysis"),
            "ads": data.get("ads"),
            "show_balance": options.get("show_balance", True),
            "show_meters": options.get("show_meters", True),
            "show_graphs": options.get("show_graphs", True),
        }


class KvadoMeterSensor(CoordinatorEntity[KvadoCoordinator], SensorEntity):
    """Last submitted reading of one meter (or one tariff of a meter)."""

    _attr_has_entity_name = True
    _attr_translation_key = "meter"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(
        self,
        coordinator: KvadoCoordinator,
        account: dict[str, Any],
        meter: dict[str, Any],
    ) -> None:
        super().__init__(coordinator)
        self._account_id = str(account["ID"])
        self._meter_key = meter["key"]
        self._attr_unique_id = f"{self._account_id}_meter_{meter['key']}"
        self._attr_native_unit_of_measurement = meter.get("unit")
        self._attr_translation_placeholders = {"name": meter["name"]}
        meter_type = meter.get("type") or ""
        self._attr_icon = METER_TYPES.get(meter_type, (None, "mdi:gauge"))[1]
        self._attr_device_info = _device_info(account)

    def _meter(self) -> dict[str, Any] | None:
        account = (self.coordinator.data or {}).get("accounts", {}).get(self._account_id)
        if not account:
            return None
        for meter in account.get("meters", []):
            if meter.get("key") == self._meter_key:
                return meter
        return None

    @property
    def native_value(self) -> float | None:
        meter = self._meter()
        return meter.get("value") if meter else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meter = self._meter() or {}
        return {
            "meter_id": meter.get("meter_id"),
            "tariff_id": meter.get("bet_id"),
            "meter_type": meter.get("type"),
            "submitted_this_period": meter.get("submitted"),
            "details": meter.get("details"),
        }
