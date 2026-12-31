from __future__ import annotations

import asyncio
import logging
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.ssdp import (
    ATTR_UPNP_FRIENDLY_NAME,
    SsdpServiceInfo,
)
from .pyevonic import Evonic, EvonicConnectionError

from .const import DOMAIN, LOGGER


class EvonicConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle Evonic config flow"""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Get the options flow for this handler."""
        return EvonicOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle user step."""
        errors = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if not host:
                errors["base"] = "invalid_host"
                return self.async_show_form(
                    step_id="user",
                    data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
                    errors=errors or {},
                )
            try:
                device = await self._async_get_device(host)
            except (EvonicConnectionError, OSError, asyncio.TimeoutError):
                errors["base"] = "cannot_connect"
            except Exception:
                LOGGER.exception("Unexpected error connecting to Evonic host")
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(device.info.ssdp)
                self._abort_if_unique_id_configured(
                    updates={CONF_HOST: host}
                )
                return self.async_create_entry(
                    title=device.info.ssdp, data={CONF_HOST: host}
                )
        else:
            user_input = {}

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
            errors=errors or {},
        )

    async def async_step_ssdp(self, discovery_info: SsdpServiceInfo) -> FlowResult:
        """Handle SSDP discovery."""
        LOGGER.debug("SSDP discovery triggered for Evonic: %s", discovery_info)
        host = str(urlparse(discovery_info.ssdp_location).hostname)
        friendly_name = discovery_info.upnp.get(ATTR_UPNP_FRIENDLY_NAME, host)

        # Entries created or ignored by earlier versions may be keyed on the UDN
        await self.async_set_unique_id(discovery_info.ssdp_udn)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        # The friendly name is the device's SSDP name, which the user step uses as
        # the unique ID, so both routes must agree or the device is found twice
        if ATTR_UPNP_FRIENDLY_NAME in discovery_info.upnp:
            await self.async_set_unique_id(friendly_name)
            self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        self._host = host
        self._friendly_name = friendly_name
        self.context["title_placeholders"] = {"name": friendly_name}
        return await self.async_step_ssdp_confirm()

    async def async_step_ssdp_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm SSDP discovery."""
        errors = {}

        if user_input is not None:
            try:
                await self._async_get_device(self._host)
            except (EvonicConnectionError, OSError, asyncio.TimeoutError):
                errors["base"] = "cannot_connect"
            except Exception:
                LOGGER.exception("Unexpected error connecting to Evonic host")
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=self._friendly_name,
                    data={CONF_HOST: self._host},
                )

        return self.async_show_form(
            step_id="ssdp_confirm",
            description_placeholders={
                "name": self._friendly_name,
                "host": self._host,
            },
            errors=errors,
        )

    async def _async_get_device(self, host):
        session = async_get_clientsession(self.hass)
        evonic = Evonic(host, session=session)
        await evonic.get_config()
        return await evonic.get_device()


class EvonicOptionsFlow(OptionsFlow):
    """Handle Evonic options flow."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        errors = {}

        if user_input is not None:
            new_host = user_input[CONF_HOST].strip()
            if not new_host:
                errors["base"] = "invalid_host"
            else:
                existing_host = self.config_entry.data.get(CONF_HOST, "")
                if new_host != existing_host:
                    # Validate the new host by attempting to connect
                    try:
                        session = async_get_clientsession(self.hass)
                        evonic = Evonic(new_host, session=session)
                        await evonic.get_config()
                    except (EvonicConnectionError, OSError, asyncio.TimeoutError):
                        errors["base"] = "cannot_connect"
                    except Exception:
                        LOGGER.exception("Unexpected error validating Evonic host")
                        errors["base"] = "cannot_connect"
                    else:
                        # Update the config entry data with the new host
                        self.hass.config_entries.async_update_entry(
                            self.config_entry,
                            data={**self.config_entry.data, CONF_HOST: new_host},
                        )
                        await self.hass.config_entries.async_reload(
                            self.config_entry.entry_id
                        )
                        return self.async_create_entry(
                            title="", data=dict(self.config_entry.options)
                        )
                else:
                    return self.async_create_entry(
                        title="", data=dict(self.config_entry.options)
                    )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_HOST,
                        default=self.config_entry.data.get(CONF_HOST, ""),
                    ): str,
                }
            ),
            errors=errors,
        )
