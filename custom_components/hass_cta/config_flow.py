"""Config flow and options flow for CTA Heat Pump."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_MESSAGE_WAIT_MS,
    CONF_SCAN_INTERVAL,
    CONF_SLAVE,
    CONF_TIMEOUT,
    DEFAULT_MESSAGE_WAIT_MS,
    DEFAULT_NAME,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE,
    DEFAULT_TIMEOUT,
    DOMAIN,
)
from .modbus_client import CtaModbusClient, CtaModbusError

_LOGGER = logging.getLogger(__name__)


def _number_box(min_val: int, max_val: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=min_val,
            max=max_val,
            step=1,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _user_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    defaults = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(
                CONF_PORT, default=int(defaults.get(CONF_PORT, DEFAULT_PORT))
            ): _number_box(1, 65535),
            vol.Required(
                CONF_SLAVE, default=int(defaults.get(CONF_SLAVE, DEFAULT_SLAVE))
            ): _number_box(1, 247),
            vol.Optional(
                CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)
            ): str,
        }
    )


async def _validate_connection(user_input: dict[str, Any]) -> None:
    client = CtaModbusClient(
        host=user_input[CONF_HOST].strip(),
        port=int(user_input[CONF_PORT]),
        slave=int(user_input[CONF_SLAVE]),
        timeout=DEFAULT_TIMEOUT,
        message_wait_ms=0,
    )
    try:
        await client.test_connection()
    finally:
        await client.close()


class CtaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle GUI configuration for CTA Heat Pump."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            slave = int(user_input[CONF_SLAVE])
            title = user_input.get(CONF_NAME, "").strip() or DEFAULT_NAME
            cleaned = {
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_SLAVE: slave,
                CONF_NAME: title,
            }

            await self.async_set_unique_id(f"{host}:{port}:{slave}")
            self._abort_if_unique_id_configured()

            try:
                await _validate_connection(cleaned)
            except CtaModbusError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error connecting to CTA heat pump")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(title=title, data=cleaned)

        return self.async_show_form(
            step_id="user",
            data_schema=_user_schema(user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle GUI reconfiguration (e.g. IP or port change)."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            slave = int(user_input[CONF_SLAVE])
            title = user_input.get(CONF_NAME, "").strip() or DEFAULT_NAME
            cleaned = {
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_SLAVE: slave,
                CONF_NAME: title,
            }

            new_uid = f"{host}:{port}:{slave}"
            for existing in self._async_current_entries():
                if existing.entry_id != entry.entry_id and existing.unique_id == new_uid:
                    return self.async_abort(reason="already_configured")

            try:
                await _validate_connection(cleaned)
            except CtaModbusError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error reconfiguring CTA heat pump")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=new_uid,
                    title=title,
                    data=cleaned,
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_user_schema(dict(entry.data)),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> CtaOptionsFlow:
        """Return the options flow handler."""
        return CtaOptionsFlow()


class CtaOptionsFlow(OptionsFlowWithReload):
    """Handle polling and timing options in the GUI."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage polling options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=int(opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
                ): _number_box(5, 3600),
                vol.Required(
                    CONF_TIMEOUT,
                    default=int(opts.get(CONF_TIMEOUT, DEFAULT_TIMEOUT)),
                ): _number_box(1, 30),
                vol.Required(
                    CONF_MESSAGE_WAIT_MS,
                    default=int(opts.get(CONF_MESSAGE_WAIT_MS, DEFAULT_MESSAGE_WAIT_MS)),
                ): _number_box(0, 2000),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
