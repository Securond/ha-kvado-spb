"""Config flow for the KVADO SPb integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

from .api import KvadoApiClient, KvadoAuthError, KvadoError
from .const import (
    CONF_ACCOUNTS,
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_SHOW_BALANCE,
    CONF_SHOW_GRAPHS,
    CONF_SHOW_METERS,
    CONF_SHOW_SIDEBAR,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class KvadoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for KVADO SPb."""

    VERSION = 1

    def __init__(self) -> None:
        self._email: str | None = None
        self._password: str | None = None
        self._client: KvadoApiClient | None = None
        self._accounts: list[dict[str, Any]] = []

    async def _validate(
        self, email: str, password: str
    ) -> tuple[list[dict[str, Any]], str | None]:
        client = KvadoApiClient(email, password)
        try:
            await client.async_authenticate()
            accounts = await client.async_get_accounts()
        except KvadoAuthError:
            return [], "invalid_auth"
        except KvadoError:
            return [], "cannot_connect"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error during KVADO login")
            return [], "unknown"
        if not accounts:
            return [], "no_accounts"
        self._client = client
        return accounts, None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL].strip()
            password = user_input[CONF_PASSWORD]
            accounts, error = await self._validate(email, password)
            if error:
                errors["base"] = error
            else:
                await self.async_set_unique_id(email.lower())
                self._abort_if_unique_id_configured()
                self._email = email
                self._password = password
                self._accounts = accounts
                return await self.async_step_accounts()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_EMAIL): cv.string,
                    vol.Required(CONF_PASSWORD): cv.string,
                }
            ),
            errors=errors,
        )

    def _account_options(self) -> dict[str, str]:
        return {
            str(account["ID"]): (
                f"{account.get('account', '')} — "
                f"{account.get('organizationName', '')} ({account.get('address', '')})"
            )
            for account in self._accounts
        }

    async def async_step_accounts(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            selected = [str(a) for a in user_input.get(CONF_ACCOUNTS) or []]
            if not selected:
                return self.async_show_form(
                    step_id="accounts",
                    data_schema=vol.Schema(
                        {
                            vol.Required(
                                CONF_ACCOUNTS, default=list(self._account_options())
                            ): cv.multi_select(self._account_options())
                        }
                    ),
                    errors={"base": "no_accounts_selected"},
                )
            first = next(
                (a for a in self._accounts if str(a["ID"]) == selected[0]), {}
            )
            title = f"КВАДО {first.get('account', '')}".strip()
            return self.async_create_entry(
                title=title,
                data={
                    CONF_EMAIL: self._email,
                    CONF_PASSWORD: self._password,
                    CONF_ACCOUNTS: selected,
                },
            )

        options = self._account_options()
        return self.async_show_form(
            step_id="accounts",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_ACCOUNTS, default=list(options)
                    ): cv.multi_select(options)
                }
            ),
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        self._email = entry_data.get(CONF_EMAIL)
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if user_input is not None:
            accounts, error = await self._validate(
                self._email or entry.data[CONF_EMAIL], user_input[CONF_PASSWORD]
            )
            if error:
                errors["base"] = error
            else:
                self._accounts = accounts
                return self.async_update_reload_and_abort(
                    entry,
                    data={**entry.data, CONF_PASSWORD: user_input[CONF_PASSWORD]},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): cv.string}),
            errors=errors,
            description_placeholders={"email": entry.data[CONF_EMAIL]},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return KvadoOptionsFlow()


class KvadoOptionsFlow(OptionsFlow):
    """Options flow: re-select accounts."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self.config_entry
        errors: dict[str, str] = {}

        if user_input is not None:
            selected = [str(a) for a in user_input.get(CONF_ACCOUNTS) or []]
            if selected:
                return self.async_create_entry(
                    data={
                        CONF_ACCOUNTS: selected,
                        CONF_SHOW_SIDEBAR: bool(user_input.get(CONF_SHOW_SIDEBAR, True)),
                        CONF_SHOW_BALANCE: bool(user_input.get(CONF_SHOW_BALANCE, True)),
                        CONF_SHOW_METERS: bool(user_input.get(CONF_SHOW_METERS, True)),
                        CONF_SHOW_GRAPHS: bool(user_input.get(CONF_SHOW_GRAPHS, True)),
                    }
                )
            errors["base"] = "no_accounts_selected"

        client = KvadoApiClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
        try:
            await client.async_authenticate()
            accounts = await client.async_get_accounts()
        except KvadoError:
            return self.async_abort(reason="cannot_connect")

        options = {
            str(account["ID"]): (
                f"{account.get('account', '')} — "
                f"{account.get('organizationName', '')}"
            )
            for account in accounts
        }
        current = [
            str(a)
            for a in entry.options.get(CONF_ACCOUNTS, entry.data.get(CONF_ACCOUNTS, []))
        ]
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_ACCOUNTS, default=current
                    ): cv.multi_select(options),
                    vol.Optional(
                        CONF_SHOW_SIDEBAR,
                        default=entry.options.get(CONF_SHOW_SIDEBAR, True),
                    ): cv.boolean,
                    vol.Optional(
                        CONF_SHOW_BALANCE,
                        default=entry.options.get(CONF_SHOW_BALANCE, True),
                    ): cv.boolean,
                    vol.Optional(
                        CONF_SHOW_METERS,
                        default=entry.options.get(CONF_SHOW_METERS, True),
                    ): cv.boolean,
                    vol.Optional(
                        CONF_SHOW_GRAPHS,
                        default=entry.options.get(CONF_SHOW_GRAPHS, True),
                    ): cv.boolean,
                }
            ),
            errors=errors,
        )
