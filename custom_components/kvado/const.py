"""Constants for the KVADO SPb integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "kvado"

API_BASE = "https://api.mobile.pc.kvado.ru"
API_CERTIFICATE = (
    "K6zJ74q8pH49MeKZNqe4BZYymgdjCAxdKJTS37umE8s84rLxu7BCYnRY6CDYbNHf"
)
API_HEADERS = {
    "Kvado-Certificate": API_CERTIFICATE,
    "App-Source": "app_lk_citizen",
    "Connection": "Keep-Alive",
    "Content-Type": "application/json; charset=UTF-8",
    "User-Agent": "AndroidResidentAccount/1.0",
}

CONF_EMAIL = "email"
CONF_PASSWORD = "password"
CONF_ACCOUNTS = "accounts"
CONF_SHOW_SIDEBAR = "show_sidebar"
CONF_SHOW_BALANCE = "show_balance"
CONF_SHOW_METERS = "show_meters"
CONF_SHOW_GRAPHS = "show_graphs"

PANEL_URL = "kvado"
PANEL_STATIC_URL = "/api/kvado_panel"

DEFAULT_UPDATE_INTERVAL = timedelta(minutes=30)
REQUEST_TIMEOUT = 30

METER_TYPES = {
    "coldWater": ("Холодная вода", "mdi:water"),
    "hotWater": ("Горячая вода", "mdi:water-boiler"),
    "electricity": ("Электричество", "mdi:flash"),
    "heatExchanger": ("Распределитель тепла", "mdi:radiator"),
    "heatMeter": ("Теплосчётчик", "mdi:radiator"),
}

UNIT_MAP = {
    "куб.м": "m³",
    "кВт·ч": "kWh",
    "Гкал": "Gcal",
}
