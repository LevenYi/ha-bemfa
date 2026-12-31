"""Config flow for bemfa integration."""
from __future__ import annotations

import hashlib
import logging
import re
from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .sync import Sync
from .const import (
    CATEGORY_ALL,
    CATEGORY_OTHER,
    CONF_UID,
    DOMAIN,
    OPTIONS_CATEGORY,
    OPTIONS_CONFIG,
    OPTIONS_SELECT,
    category_label,
    category_order,
)
from .service import BemfaService

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_UID): str,
    }
)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for bemfa."""

    VERSION = 1

    # Bemfa service uses uid to auth api calls. One shall provide his uid to config this integration.
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=STEP_USER_DATA_SCHEMA, last_step=True
            )

        # uid should match this regExp
        if not re.match("^[0-9a-f]{32}$", user_input[CONF_UID]):
            return self.async_show_form(
                step_id="user",
                data_schema=STEP_USER_DATA_SCHEMA,
                errors={"base": "invalid_uid"},
                last_step=True,
            )

        # Multiply integration instances with same uid may case unexpected results.
        # We treat the md5sum of each configured uid as unique.
        uid_md5 = hashlib.md5(user_input[CONF_UID].encode("utf-8")).hexdigest()
        await self.async_set_unique_id(uid_md5)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title="",
            data=user_input,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> OptionsFlowHandler:
        """Create the options flow."""
        return OptionsFlowHandler(config_entry)


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handle a option flow for bemfa."""

    # creat or modify a sync
    _is_create: bool

    # a dict to hold syncs when create / modify one of them
    # with this map we can get it in the next step
    _sync_dict: dict[str, Sync]

    # current sync we are creating or modifu
    _sync: Sync

    # current action (create/modify/destroy) while choosing a category
    _action: str

    # category filter selected before showing the sync list
    _selected_category: str

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self._entry_id = config_entry.entry_id
        self._config = (
            config_entry.options[OPTIONS_CONFIG].copy()
            if OPTIONS_CONFIG in config_entry.options
            else {}
        )
        self._selected_category = CATEGORY_ALL
        self._candidates_cache: dict[str, list[tuple[str, str, str, Sync | None]]] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "create_sync",
                "modify_sync",
                "destroy_sync",
            ],
        )

    @staticmethod
    def _category_options(categories: set[str]) -> list[SelectOptionDict]:
        """Build category selector options in display order."""
        ordered = sorted(categories, key=lambda k: (category_order(k), k))
        return [SelectOptionDict(value=CATEGORY_ALL, label="全部分类")] + [
            SelectOptionDict(value=k, label=category_label(k)) for k in ordered
        ]

    async def _async_candidates(
        self, action: str
    ) -> list[tuple[str, str, str, Sync | None]]:
        """Collect candidate syncs as (value, label, category, sync) in grouped order."""
        if action in self._candidates_cache:
            return self._candidates_cache[action]
        service = self._get_service()
        all_topics = await service.async_fetch_all_topics()
        all_syncs = service.collect_supported_syncs()
        items: list[tuple[str, str, str, Sync | None]] = []

        if action == "create_sync":
            for sync in all_syncs:
                if sync.topic not in all_topics:
                    items.append(
                        (sync.entity_id, sync.generate_option_label(), sync.category, sync)
                    )
        elif action == "modify_sync":
            for sync in all_syncs:
                if sync.topic in all_topics:
                    sync.name = all_topics[sync.topic]
                    items.append(
                        (sync.entity_id, sync.generate_option_label(), sync.category, sync)
                    )
        else:  # destroy_sync
            for sync in all_syncs:
                if sync.topic in all_topics:
                    sync.name = all_topics[sync.topic]
                    label = sync.generate_option_label()
                    items.append((sync.topic, label, sync.category, sync))
                    all_topics.pop(sync.topic)
            for topic, name in all_topics.items():
                label = "[{category}] {name}".format(
                    category=category_label(CATEGORY_OTHER), name=name
                )
                items.append((topic, label, CATEGORY_OTHER, None))

        result = sorted(
            items,
            key=lambda c: (category_order(c[2]), category_label(c[2]), c[1]),
        )
        self._candidates_cache[action] = result
        return result

    def _build_pick_schema(
        self,
        action: str,
        categories: set[str],
        candidates: list[tuple[str, str, str, Sync | None]],
    ) -> vol.Schema:
        """Build the combined category + entity list form schema."""
        schema: dict[Any, Any] = {
            vol.Required(
                OPTIONS_CATEGORY, default=self._selected_category
            ): SelectSelector(
                SelectSelectorConfig(
                    options=self._category_options(categories),
                    mode=SelectSelectorMode.DROPDOWN,
                )
            )
        }
        if candidates:
            options = [
                SelectOptionDict(value=c[0], label=c[1]) for c in candidates
            ]
            schema[vol.Optional(OPTIONS_SELECT)] = SelectSelector(
                SelectSelectorConfig(
                    options=options,
                    mode=SelectSelectorMode.LIST,
                    multiple=action == "destroy_sync",
                )
            )
        return vol.Schema(schema)

    async def _async_pick_sync(
        self, action: str, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show category and entity list in one form; changing category refreshes list."""
        candidates = await self._async_candidates(action)
        categories = {c[2] for c in candidates}
        filtered = [
            c
            for c in candidates
            if self._selected_category == CATEGORY_ALL
            or c[2] == self._selected_category
        ]

        if user_input is not None:
            chosen_category = user_input.get(OPTIONS_CATEGORY)
            if chosen_category is not None and chosen_category != self._selected_category:
                self._selected_category = chosen_category
                return await self._async_pick_sync(action)

            if OPTIONS_SELECT in user_input:
                self._is_create = action == "create_sync"
                self._sync_dict = {
                    c[0]: c[3] for c in candidates if c[3] is not None
                }
                if action == "destroy_sync":
                    service = self._get_service()
                    for topic in user_input[OPTIONS_SELECT]:
                        await service.async_destroy_sync(topic)
                        if topic in self._config:
                            self._config.pop(topic)
                    return self.async_create_entry(
                        title="", data={OPTIONS_CONFIG: self._config}
                    )
                self._sync = self._sync_dict[user_input[OPTIONS_SELECT]]
                return await self._async_step_sync_config()

            return self.async_show_form(
                step_id=action,
                data_schema=self._build_pick_schema(action, categories, filtered),
                errors={"base": "select_required"},
                last_step=False,
            )

        return self.async_show_form(
            step_id=action,
            data_schema=self._build_pick_schema(action, categories, filtered),
            last_step=False,
        )

    async def async_step_create_sync(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Create a hass-to-bemfa sync."""
        return await self._async_pick_sync("create_sync", user_input)

    async def async_step_modify_sync(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Modify a hass-to-bemfa sync."""
        return await self._async_pick_sync("modify_sync", user_input)

    async def _async_step_sync_config(self) -> FlowResult:
        """Set details of a hass-to-bemfa sync."""
        if self._sync.topic in self._config:
            self._sync.config = self._config[self._sync.topic]

        return self.async_show_form(
            step_id=self._sync.get_config_step_id(),
            data_schema=vol.Schema(self._sync.generate_details_schema()),
        )

    async def async_step_sync_config_sensor(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa sensor sync."""
        return await self._async_step_sync_config_done(user_input)

    async def async_step_sync_config_binary_sensor(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa binary sensor sync."""
        return await self._async_step_sync_config_done(user_input)

    async def async_step_sync_config_climate(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa climate sync."""
        return await self._async_step_sync_config_done(user_input)

    async def async_step_sync_config_cover(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa cover sync."""
        return await self._async_step_sync_config_done(user_input)

    async def async_step_sync_config_fan(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa fan sync."""
        return await self._async_step_sync_config_done(user_input)

    async def async_step_sync_config_light(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa light sync."""
        return await self._async_step_sync_config_done(user_input)

    async def async_step_sync_config_switch(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set details of a hass-to-bemfa switch sync."""
        return await self._async_step_sync_config_done(user_input)

    async def _async_step_sync_config_done(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        service = self._get_service()
        if self._is_create:
            await service.async_create_sync(self._sync, user_input)
        else:
            await service.async_modify_sync(self._sync, user_input)

        # store config to integration options
        if self._sync.config:
            self._config[self._sync.topic] = self._sync.config
        elif self._sync.topic in self._config:
            self._config.pop(self._sync.topic)
        return self.async_create_entry(title="", data={OPTIONS_CONFIG: self._config})

    async def async_step_destroy_sync(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Destroy hass-to-bemfa sync(s)."""
        return await self._async_pick_sync("destroy_sync", user_input)

    def _get_service(self) -> BemfaService:
        return self.hass.data[DOMAIN].get(self._entry_id)["service"]
