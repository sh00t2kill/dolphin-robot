from asyncio import sleep
from datetime import datetime, timedelta
import logging
import sys
from typing import Callable

from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.number.const import SERVICE_SET_VALUE
from homeassistant.components.remote import ATTR_ACTIVITY, SERVICE_SEND_COMMAND
from homeassistant.components.vacuum import (
    SERVICE_PAUSE,
    SERVICE_RETURN_TO_BASE,
    SERVICE_SET_FAN_SPEED,
    SERVICE_START,
    VacuumActivity,
)
from homeassistant.const import (
    ATTR_ICON,
    ATTR_MODE,
    ATTR_STATE,
    CONF_STATE,
    SERVICE_SELECT_OPTION,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo, EntityDescription
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import slugify

from ..common.calculated_state import CalculatedState
from ..common.clean_modes import CleanModes, get_clean_mode_cycle_time_key
from ..common.connectivity_status import ConnectivityStatus
from ..common.consts import (
    ATTR_ACTIONS,
    ATTR_ATTRIBUTES,
    ATTR_EXPECTED_END_TIME,
    ATTR_IS_ON,
    ATTR_RESET_FBI,
    ATTR_START_TIME,
    ATTR_STATUS,
    CLOCK_HOURS_ICON,
    CLOCK_HOURS_NONE,
    CLOCK_HOURS_TEXT,
    CONFIGURATION_URL,
    DATA_CYCLE_INFO_CLEANING_MODE,
    DATA_CYCLE_INFO_CLEANING_MODE_DURATION,
    DATA_CYCLE_INFO_CLEANING_MODE_START_TIME,
    DATA_DEBUG_WIFI_RSSI,
    DATA_ERROR_CODE,
    DATA_ERROR_TURN_ON_COUNT,
    DATA_FILTER_BAG_INDICATION_RESET_FBI,
    DATA_IS_CONNECTED,
    DATA_KEY_AWS_BROKER,
    DATA_KEY_CLEAN_MODE,
    DATA_KEY_CYCLE_COUNT,
    DATA_KEY_CYCLE_TIME,
    DATA_KEY_CYCLE_TIME_LEFT,
    DATA_KEY_FILTER_STATUS,
    DATA_KEY_LED,
    DATA_KEY_LED_INTENSITY,
    DATA_KEY_LED_MODE,
    DATA_KEY_NETWORK_NAME,
    DATA_KEY_POWER_SUPPLY_CONNECTION,
    DATA_KEY_POWER_SUPPLY_STATUS,
    DATA_KEY_PWS_ERROR,
    DATA_KEY_REFRESH_TEMPERATURE,
    DATA_KEY_REMOTE,
    DATA_KEY_RESET_FILTER_INDICATOR,
    DATA_KEY_ROBOT_ERROR,
    DATA_KEY_ROBOT_STATUS,
    DATA_KEY_ROBOT_TYPE,
    DATA_KEY_RSSI,
    DATA_KEY_STATUS,
    DATA_KEY_VACUUM,
    DATA_LED_ENABLE,
    DATA_LED_INTENSITY,
    DATA_LED_MODE,
    DATA_ROBOT_CLEAN_MODES,
    DATA_ROBOT_NAME,
    DATA_ROBOT_PRODUCT_DESCRIPTION,
    DATA_ROBOT_PRODUCT_NAME,
    DATA_SECTION_CYCLE_INFO,
    DATA_SECTION_DEBUG,
    DATA_SECTION_DYNAMIC,
    DATA_SECTION_FILTER_BAG_INDICATION,
    DATA_SECTION_IS_CONNECTED,
    DATA_SECTION_LED,
    DATA_SECTION_PWS_ERROR,
    DATA_SECTION_ROBOT_ERROR,
    DATA_SECTION_SYSTEM_STATE,
    DATA_SECTION_VERSIONS,
    DATA_SECTION_WIFI,
    DATA_SYSTEM_STATE_ROBOT_TYPE,
    DATA_SYSTEM_STATE_TURN_ON_COUNT,
    DATA_VERSIONS_PWS,
    DATA_VERSIONS_PWS_HW,
    DATA_VERSIONS_PWS_SW,
    DATA_VERSIONS_ROBOT,
    DATA_VERSIONS_ROBOT_SW,
    DATA_WIFI_NETWORK_NAME,
    DEFAULT_ENABLE,
    DEFAULT_LED_INTENSITY,
    DEFAULT_NAME,
    DOMAIN,
    DYNAMIC_DESCRIPTION_TEMPERATURE,
    DYNAMIC_TYPE_IOT_RESPONSE,
    ERROR_CLEAN_CODES,
    FILTER_BAG_ICONS,
    FILTER_BAG_STATUS,
    ICON_LED_MODES,
    LED_MODE_BLINKING,
    LED_MODE_ICON_DEFAULT,
    MANUFACTURER,
    PLATFORMS,
    RECONNECT_BACKOFF_MAX,
    SERVICE_START_CLEANING,
    SIGNAL_API_STATUS,
    SIGNAL_AWS_CLIENT_STATUS,
    UPDATE_API_INTERVAL,
    UPDATE_WS_INTERVAL,
    WS_TEMPERATURE_LAST_UPDATE,
)
from ..common.device_info import (
    SUPPORTS_VIA_DEVICE_ID,
    device_info_as_dict,
    find_device,
)
from ..common.joystick_direction import JoystickDirection
from ..models.system_details import SystemDetails
from .aws_client import AWSClient
from .config_manager import ConfigManager
from .rest_api import RestAPI

_LOGGER = logging.getLogger(__name__)


class MyDolphinPlusCoordinator(DataUpdateCoordinator):
    """My custom coordinator."""

    _api: RestAPI
    _aws_client: AWSClient | None

    _data_mapping: dict[str, Callable[[EntityDescription], dict | None]] | None
    _system_details: SystemDetails

    _last_update_api: float
    _last_update_ws: float

    def __init__(self, hass, config_manager: ConfigManager):
        """Initialize my coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=config_manager.name,
            update_interval=UPDATE_WS_INTERVAL,
            update_method=self._async_update_data,
        )

        self._api = RestAPI(hass, config_manager)
        self._aws_client = AWSClient(hass, config_manager, self._on_mqtt_data_update)

        self._config_manager = config_manager

        self._data_mapping = None
        self._system_details = SystemDetails()

        self._last_update_api = 0
        self._last_update_ws = 0
        self._reconnection_attempts = 0
        self._reauth_in_progress = False

        # MQTT debouncing
        self._mqtt_debouncer = Debouncer(
            hass,
            _LOGGER,
            cooldown=1.0,
            immediate=False,
            function=self._debounced_mqtt_refresh,
        )

        # Safety net for maximum MQTT delay
        self._last_mqtt_refresh = 0
        self._max_mqtt_delay = 5.0

        self._load_signal_handlers()

    @property
    def robot_name(self):
        robot_name = self.api_data.get(DATA_ROBOT_NAME)

        if robot_name is None or robot_name == "":
            robot_name = DEFAULT_NAME

        return robot_name

    @property
    def api_data(self) -> dict:
        data = self._api.data

        return data

    @property
    def clean_modes(self) -> list[str]:
        """Return the clean modes the robot supports and pickup, or every mode."""
        clean_modes = self.api_data.get(DATA_ROBOT_CLEAN_MODES)
        if not clean_modes:
            return list(CleanModes)

        return [*clean_modes, CleanModes.PICKUP]

    @property
    def aws_data(self) -> dict:
        data = self._aws_client.data

        return data

    @property
    def is_power_supply_online(self) -> bool:
        """
        Return whether the power supply is connected to the Maytronics cloud.

        AWS keeps the robot's last state while it is offline and holds
        commands until it comes back, so neither means anything until then.
        Online until the robot's state says otherwise.
        """
        is_connected = self.aws_data.get(DATA_SECTION_IS_CONNECTED, {})

        return is_connected.get(DATA_IS_CONNECTED) is not False

    @property
    def config_manager(self) -> ConfigManager:
        config_manager = self._config_manager

        return config_manager

    async def on_home_assistant_start(self, _event_data: Event):
        await self.initialize()

    async def terminate(self):
        await self._aws_client.terminate()

    async def async_request_temperature(self) -> None:
        """Request a new reading; MQTT will update the sensor when it arrives."""
        if self._aws_client.status != ConnectivityStatus.CONNECTED:
            raise HomeAssistantError("MyDolphin Plus is not connected to the broker")

        self._aws_client.request_temperature()

    async def initialize(self):
        self._build_data_mapping()

        self._create_power_supply_device()

        entry = self.config_manager.entry
        await self.hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

        _LOGGER.info(f"Start loading {DOMAIN} integration, Entry ID: {entry.entry_id}")

        await self.async_request_refresh()

        await self._api.initialize()

    def _load_signal_handlers(self):
        @callback
        def on_api_status_changed(entry_id: str, status: ConnectivityStatus):
            self.hass.async_create_task(self._on_api_status_changed(entry_id, status))

        @callback
        def on_aws_client_status_changed(entry_id: str, status: ConnectivityStatus):
            self.hass.async_create_task(
                self._on_aws_client_status_changed(entry_id, status)
            )

        self.config_entry.async_on_unload(
            async_dispatcher_connect(
                self.hass, SIGNAL_API_STATUS, on_api_status_changed
            )
        )

        self.config_entry.async_on_unload(
            async_dispatcher_connect(
                self.hass, SIGNAL_AWS_CLIENT_STATUS, on_aws_client_status_changed
            )
        )

    def get_device_debug_data(self) -> dict:
        config_data = self._config_manager.get_debug_data()

        data = {
            "config": config_data,
            "api": self.api_data,
            "aws_client": self._aws_client.data,
        }

        return data

    def get_device(self) -> DeviceInfo:
        """Return the robot, which connects to the cloud through the power supply."""
        data = self.api_data

        versions = self.aws_data.get(DATA_SECTION_VERSIONS, {})
        robot_version = versions.get(DATA_VERSIONS_ROBOT, {})

        # The robot reports its hardware version as "00"; the robot type
        # (for example S4) says more about the hardware
        system_state = self.aws_data.get(DATA_SECTION_SYSTEM_STATE, {})
        robot_type = system_state.get(DATA_SYSTEM_STATE_ROBOT_TYPE)

        serial_number = self.config_manager.serial_number

        device_info = DeviceInfo(
            identifiers={(DEFAULT_NAME, serial_number)},
            name=self.robot_name,
            model=data.get(DATA_ROBOT_PRODUCT_DESCRIPTION),
            model_id=data.get(DATA_ROBOT_PRODUCT_NAME),
            manufacturer=MANUFACTURER,
            serial_number=serial_number,
            hw_version=robot_type,
            sw_version=robot_version.get(DATA_VERSIONS_ROBOT_SW),
            configuration_url=CONFIGURATION_URL,
            **self._via_power_supply(),
        )

        return device_info

    def get_power_supply_device(self) -> DeviceInfo:
        """Return the power supply, which holds the Wi-Fi and cloud connection."""
        versions = self.aws_data.get(DATA_SECTION_VERSIONS, {})
        pws_version = versions.get(DATA_VERSIONS_PWS, {})

        # "00" is the only hardware version seen so far and tells the user
        # nothing, so leave the field empty
        hw_version = pws_version.get(DATA_VERSIONS_PWS_HW)
        if hw_version == "00":
            hw_version = None

        device_info = DeviceInfo(
            identifiers={(DEFAULT_NAME, self._power_supply_id)},
            name=f"{self.robot_name} Power Supply",
            manufacturer=MANUFACTURER,
            model="Power Supply",
            hw_version=hw_version,
            sw_version=pws_version.get(DATA_VERSIONS_PWS_SW),
            configuration_url=CONFIGURATION_URL,
        )

        return device_info

    @property
    def _power_supply_id(self) -> str:
        return f"{self.config_manager.serial_number}_power_supply"

    def _via_power_supply(self) -> dict:
        """Link the robot to the power supply device.

        From Home Assistant 2026.8 by the power supply's device ID (`via_device` is
        deprecated and stops working in 2027.8), so once that device exists.
        """
        if not SUPPORTS_VIA_DEVICE_ID:
            return {"via_device": (DEFAULT_NAME, self._power_supply_id)}

        entry = self.config_manager.entry
        if entry is None:
            return {}

        power_supply = find_device(
            dr.async_get(self.hass),
            entry.entry_id,
            {(DEFAULT_NAME, self._power_supply_id)},
        )

        return {} if power_supply is None else {"via_device_id": power_supply.id}

    def _create_power_supply_device(self):
        """Create the power supply before the robot device that links to it."""
        device_registry = dr.async_get(self.hass)

        device_registry.async_get_or_create(
            config_entry_id=self.config_manager.entry.entry_id,
            **device_info_as_dict(self.get_power_supply_device()),
        )

    def _update_device_registry(self):
        """Copy the product and versions onto the devices once they load."""
        device_registry = dr.async_get(self.hass)
        entry_id = self.config_manager.entry.entry_id

        for device_info in (self.get_power_supply_device(), self.get_device()):
            fields = device_info_as_dict(device_info)
            device = find_device(device_registry, entry_id, fields.get("identifiers"))

            if device is None:
                continue

            changes = {
                key: fields.get(key)
                for key in (
                    "model",
                    "model_id",
                    "hw_version",
                    "sw_version",
                    "serial_number",
                    "via_device_id",
                )
                if fields.get(key) is not None
                and getattr(device, key) != fields.get(key)
            }

            if changes:
                device_registry.async_update_device(device.id, **changes)

    async def _on_api_status_changed(self, entry_id: str, status: ConnectivityStatus):
        if entry_id != self._config_manager.entry_id:
            return

        if status == ConnectivityStatus.CONNECTED:
            self._reconnection_attempts = 0  # Reset backoff counter on success
            self._reauth_in_progress = False

            await self._api.update()

            await self._aws_client.update_api_data(self.api_data)

            await self._aws_client.initialize()

        elif status in [
            ConnectivityStatus.FAILED,
            ConnectivityStatus.INVALID_CREDENTIALS,
            ConnectivityStatus.EXPIRED_TOKEN,
        ]:
            if status == ConnectivityStatus.EXPIRED_TOKEN:
                await self._start_reauth_if_needed()
            await self._handle_connection_failure()

    async def _start_reauth_if_needed(self):
        if self._reauth_in_progress:
            return

        entry = self.config_manager.entry
        if entry is None:
            return

        try:
            # ConfigEntry.async_start_reauth is a sync @callback that returns
            # None; awaiting it raised "'NoneType' object can't be awaited"
            # and the reauth prompt never appeared.
            entry.async_start_reauth(self.hass)
            self._reauth_in_progress = True
            _LOGGER.warning("Started Home Assistant reauthentication flow")
        except Exception as ex:
            _LOGGER.error(f"Failed to start Home Assistant reauthentication flow: {ex}")

    async def _on_aws_client_status_changed(
        self, entry_id: str, status: ConnectivityStatus
    ):
        if entry_id != self._config_manager.entry_id:
            return

        if status == ConnectivityStatus.CONNECTED:
            self._reconnection_attempts = 0  # Reset backoff counter on success
            await self._aws_client.update()

        if status in [ConnectivityStatus.FAILED, ConnectivityStatus.NOT_CONNECTED]:
            await self._handle_connection_failure()

    def _on_mqtt_data_update(self):
        """Callback when MQTT data is updated - with max delay safety net."""
        if self.hass is None:
            return

        now = datetime.now().timestamp()
        time_since_last = now - self._last_mqtt_refresh

        # Safety net: force refresh if waited too long
        if time_since_last >= self._max_mqtt_delay:
            self._last_mqtt_refresh = now
            # Use call_soon_threadsafe to schedule from a different thread
            self.hass.loop.call_soon_threadsafe(
                lambda: self.hass.async_create_task(self.async_request_refresh())
            )

        else:
            # Normal debounced call
            self.hass.loop.call_soon_threadsafe(
                lambda: self.hass.async_create_task(self._mqtt_debouncer.async_call())
            )

    async def _debounced_mqtt_refresh(self):
        """Execute coordinator refresh - called by debouncer after cooldown."""
        self._last_mqtt_refresh = datetime.now().timestamp()
        await self.async_request_refresh()
        _LOGGER.debug("Executed debounced MQTT refresh")

    async def _handle_connection_failure(self):
        await self._aws_client.terminate()

        # Calculate exponential backoff: 1min, 2min, 4min, 8min, 15min (max)
        backoff_minutes = min(
            2**self._reconnection_attempts, RECONNECT_BACKOFF_MAX.total_seconds() / 60
        )
        backoff_interval = timedelta(minutes=backoff_minutes)

        self._reconnection_attempts += 1

        _LOGGER.warning(
            f"Connection failure - reconnection attempt #{self._reconnection_attempts}, "
            f"waiting {backoff_minutes} minute(s) before retry"
        )

        await sleep(backoff_interval.total_seconds())
        await self._api.initialize()

    async def _async_update_data(self):
        """Fetch parameters from API endpoint.

        This is the place to pre-process the parameters to lookup tables
        so entities can quickly look up their parameters.
        """
        try:
            api_connected = self._api.status == ConnectivityStatus.CONNECTED
            aws_client_connected = (
                self._aws_client.status == ConnectivityStatus.CONNECTED
            )

            is_ready = api_connected and aws_client_connected

            if is_ready:
                now = datetime.now().timestamp()

                if now - self._last_update_api >= UPDATE_API_INTERVAL.total_seconds():
                    await self._api.update()

                    self._last_update_api = now

                if now - self._last_update_ws >= UPDATE_WS_INTERVAL.total_seconds():
                    await self._aws_client.update()

                    self._last_update_ws = now

                self._set_system_status_details()

                self._update_device_registry()

            return {}

        except Exception as err:
            raise UpdateFailed(f"Error communicating with API: {err}")

    def _build_data_mapping(self):
        data_mapping = {
            slugify(DATA_KEY_STATUS): self._get_status_data,
            slugify(DATA_KEY_RSSI): self._get_rssi_data,
            slugify(DATA_KEY_NETWORK_NAME): self._get_network_name_data,
            slugify(DATA_KEY_CLEAN_MODE): self._get_clean_mode_data,
            slugify(DATA_KEY_POWER_SUPPLY_STATUS): self._get_power_supply_status_data,
            slugify(DATA_KEY_ROBOT_STATUS): self._get_robot_status_data,
            slugify(DATA_KEY_ROBOT_TYPE): self._get_robot_type_data,
            slugify(DATA_KEY_CYCLE_COUNT): self._get_cycle_count_data,
            slugify(DATA_KEY_VACUUM): self._get_vacuum_data,
            slugify(DATA_KEY_REMOTE): self._get_remote_data,
            slugify(DATA_KEY_LED_MODE): self._get_led_mode_data,
            slugify(DATA_KEY_LED): self._get_led_data,
            slugify(DATA_KEY_LED_INTENSITY): self._get_led_intensity_data,
            slugify(DATA_KEY_FILTER_STATUS): self._get_filter_status_data,
            slugify(DATA_KEY_REFRESH_TEMPERATURE): self._get_refresh_temperature_data,
            slugify(
                DATA_KEY_RESET_FILTER_INDICATOR
            ): self._get_reset_filter_indicator_data,
            slugify(DATA_KEY_CYCLE_TIME): self._get_cycle_time_data,
            slugify(DATA_KEY_CYCLE_TIME_LEFT): self._get_cycle_time_left_data,
            slugify(DATA_KEY_AWS_BROKER): self._get_aws_broker_data,
            slugify(
                DATA_KEY_POWER_SUPPLY_CONNECTION
            ): self._get_power_supply_connection_data,
            slugify(DATA_KEY_ROBOT_ERROR): self._get_robot_error_data,
            slugify(DATA_KEY_PWS_ERROR): self._get_pws_error_data,
            slugify(DYNAMIC_DESCRIPTION_TEMPERATURE): self._get_temperature_data,
        }

        for clean_mode in list(CleanModes):
            key = get_clean_mode_cycle_time_key(CleanModes(clean_mode))
            data_mapping[key] = self._get_clean_mode_cycle_time_data

        self._data_mapping = data_mapping

        _LOGGER.debug(f"Data retrieval mapping created, Mapping: {self._data_mapping}")

    def get_data(self, entity_description: EntityDescription) -> dict | None:
        result = None

        try:
            handler = self._data_mapping.get(entity_description.key)

            if handler is None:
                _LOGGER.error(
                    f"Handler was not found for {entity_description.key}, Entity Description: {entity_description}"
                )

            else:
                if self._system_details.is_updated:
                    result = handler(entity_description)

        except Exception as ex:
            exc_type, exc_obj, tb = sys.exc_info()
            line_number = tb.tb_lineno

            _LOGGER.error(
                f"Failed to extract data for {entity_description}, Error: {ex}, Line: {line_number}"
            )

        return result

    def get_device_action(
        self, entity_description: EntityDescription, action_key: str
    ) -> Callable:
        device_data = self.get_data(entity_description)
        actions = device_data.get(ATTR_ACTIONS)
        async_action = actions.get(action_key)

        return async_action

    def _get_status_data(self, _entity_description) -> dict | None:
        state = self._system_details.calculated_state

        result = {
            ATTR_STATE: None if state is None else state.lower(),
            ATTR_ATTRIBUTES: self._system_details.data,
        }

        return result

    def _get_rssi_data(self, _entity_description) -> dict | None:
        debug = self.aws_data.get(DATA_SECTION_DEBUG, {})
        state = debug.get(DATA_DEBUG_WIFI_RSSI, 0)

        result = {ATTR_STATE: state}

        return result

    def _get_temperature_data(self, _entity_description) -> dict | None:
        dynamic = self.aws_data.get(DATA_SECTION_DYNAMIC) or {}
        iot_response = dynamic.get(DYNAMIC_TYPE_IOT_RESPONSE)

        # The power supply can publish an iotResponse with no content.
        if not isinstance(iot_response, dict):
            return {ATTR_STATE: None}

        temperature_int = iot_response.get(DYNAMIC_DESCRIPTION_TEMPERATURE)

        if temperature_int is None:
            return {ATTR_STATE: None}

        state_str = str(temperature_int)
        state_str_fixed = f"{state_str[:2]}.{state_str[2:].ljust(2, '0')}"
        state = float(state_str_fixed)

        result = {ATTR_STATE: state}
        reported_at = self.aws_data.get(WS_TEMPERATURE_LAST_UPDATE)
        if reported_at is not None:
            result[ATTR_ATTRIBUTES] = {WS_TEMPERATURE_LAST_UPDATE: reported_at}

        return result

    def _get_network_name_data(self, _entity_description) -> dict | None:
        wifi = self.aws_data.get(DATA_SECTION_WIFI, {})
        net_name = wifi.get(DATA_WIFI_NETWORK_NAME)

        result = {ATTR_STATE: net_name}

        return result

    def _get_clean_mode_data(self, _entity_description) -> dict | None:
        cycle_info = self.aws_data.get(DATA_SECTION_CYCLE_INFO, {})
        cleaning_mode = cycle_info.get(DATA_CYCLE_INFO_CLEANING_MODE, {})
        mode = cleaning_mode.get(ATTR_MODE, CleanModes.REGULAR)

        result = {ATTR_STATE: mode}

        return result

    def _get_power_supply_status_data(self, _entity_description) -> dict | None:
        state = self._system_details.power_unit_state.lower()

        result = {ATTR_STATE: None if state is None else state.lower()}

        return result

    def _get_robot_status_data(self, _entity_description) -> dict | None:
        state = self._system_details.robot_state.lower()

        result = {ATTR_STATE: None if state is None else state.lower()}

        return result

    def _get_robot_type_data(self, _entity_description) -> dict | None:
        state = self._system_details.robot_type

        result = {ATTR_STATE: state}

        return result

    def _get_cycle_count_data(self, _entity_description) -> dict | None:
        state = self._system_details.turn_on_count

        result = {ATTR_STATE: state}

        return result

    def _get_vacuum_data(self, _entity_description) -> dict | None:
        cycle_info = self.aws_data.get(DATA_SECTION_CYCLE_INFO, {})
        cleaning_mode = cycle_info.get(DATA_CYCLE_INFO_CLEANING_MODE, {})
        mode = cleaning_mode.get(ATTR_MODE, CleanModes.REGULAR)

        state = self._system_details.vacuum_state

        result = {
            ATTR_STATE: state,
            ATTR_ATTRIBUTES: {ATTR_MODE: mode},
            ATTR_ACTIONS: {
                SERVICE_START: self._vacuum_start,
                SERVICE_START_CLEANING: self._start_cleaning,
                SERVICE_PAUSE: self._vacuum_pause,
                SERVICE_SET_FAN_SPEED: self._set_cleaning_mode,
                SERVICE_RETURN_TO_BASE: self._pickup,
            },
        }

        return result

    def _get_remote_data(self, _entity_description) -> dict | None:
        state = self._system_details.is_manual_mode
        activity = self._system_details.activity

        result = {
            ATTR_STATE: state,
            ATTR_ATTRIBUTES: {ATTR_ACTIVITY: activity},
            ATTR_ACTIONS: {
                SERVICE_SEND_COMMAND: self._set_joystick_mode,
                SERVICE_TURN_OFF: self._exit_joystick_mode,
            },
        }

        return result

    def _get_led_mode_data(self, _entity_description) -> dict | None:
        led = self.aws_data.get(DATA_SECTION_LED, {})
        led_mode = str(led.get(DATA_LED_MODE, LED_MODE_BLINKING))

        result = {
            ATTR_STATE: led_mode,
            ATTR_ICON: ICON_LED_MODES.get(led_mode, LED_MODE_ICON_DEFAULT),
            ATTR_ACTIONS: {SERVICE_SELECT_OPTION: self._set_led_mode},
        }

        return result

    def _get_led_data(self, _entity_description) -> dict | None:
        led = self.aws_data.get(DATA_SECTION_LED, {})
        led_enable = led.get(DATA_LED_ENABLE, DEFAULT_ENABLE)

        result = {
            ATTR_IS_ON: led_enable,
            ATTR_ACTIONS: {
                SERVICE_TURN_ON: self._set_led_enabled,
                SERVICE_TURN_OFF: self._set_led_disabled,
            },
        }

        return result

    def _get_led_intensity_data(self, _entity_description) -> dict | None:
        led = self.aws_data.get(DATA_SECTION_LED, {})
        led_intensity = led.get(DATA_LED_INTENSITY, DEFAULT_LED_INTENSITY)

        result = {
            ATTR_STATE: led_intensity,
            ATTR_ACTIONS: {
                SERVICE_SET_VALUE: self._set_led_intensity,
            },
        }

        return result

    def _get_filter_status_data(self, _entity_description) -> dict | None:
        filter_bag_indication = self.aws_data.get(
            DATA_SECTION_FILTER_BAG_INDICATION, {}
        )
        filter_state = filter_bag_indication.get(CONF_STATE, -1)
        reset_fbi = filter_bag_indication.get(
            DATA_FILTER_BAG_INDICATION_RESET_FBI, False
        )
        state = None

        for state_name in FILTER_BAG_STATUS:
            state_range = FILTER_BAG_STATUS.get(state_name)
            state_range_min = int(state_range[0])
            state_range_max = int(state_range[1])

            is_in_range = state_range_max >= filter_state >= state_range_min

            if is_in_range:
                state = state_name
                break

        result = {
            ATTR_STATE: state,
            ATTR_ATTRIBUTES: {
                ATTR_RESET_FBI: reset_fbi,
                ATTR_STATUS: filter_state,
            },
            ATTR_ICON: FILTER_BAG_ICONS.get(state),
        }

        return result

    def _get_refresh_temperature_data(self, _entity_description) -> dict | None:
        return {
            ATTR_ACTIONS: {
                SERVICE_PRESS: self._refresh_temperature,
            },
        }

    async def _refresh_temperature(self, _entity_description: EntityDescription):
        await self.async_request_temperature()

    def _get_reset_filter_indicator_data(self, _entity_description) -> dict | None:
        filter_bag_indication = self.aws_data.get(
            DATA_SECTION_FILTER_BAG_INDICATION, {}
        )
        filter_state = filter_bag_indication.get(CONF_STATE, -1)
        reset_fbi = filter_bag_indication.get(
            DATA_FILTER_BAG_INDICATION_RESET_FBI, False
        )

        result = {
            ATTR_ATTRIBUTES: {
                ATTR_RESET_FBI: reset_fbi,
                ATTR_STATUS: filter_state,
            },
            ATTR_ACTIONS: {
                SERVICE_PRESS: self._reset_filter_indicator,
            },
        }

        return result

    def _get_cycle_time_data(self, _entity_description) -> dict | None:
        cycle_info = self.aws_data.get(DATA_SECTION_CYCLE_INFO, {})
        cleaning_mode = cycle_info.get(DATA_CYCLE_INFO_CLEANING_MODE, {})

        cycle_time_minutes = cleaning_mode.get(
            DATA_CYCLE_INFO_CLEANING_MODE_DURATION, 0
        )

        attributes = {}

        if not cycle_time_minutes:
            cycle_time_minutes = None
            cycle_time_hours = None

        else:
            cycle_time = timedelta(minutes=cycle_time_minutes)
            cycle_time_hours = int(cycle_time / timedelta(hours=1))

            cycle_start_time_ts = cycle_info.get(
                DATA_CYCLE_INFO_CLEANING_MODE_START_TIME, 0
            )
            cycle_start_time = self._get_date_time_from_timestamp(cycle_start_time_ts)

            attributes[ATTR_START_TIME] = cycle_start_time

        icon = self._get_hour_icon(cycle_time_hours)

        result = {
            ATTR_STATE: cycle_time_minutes,
            ATTR_ATTRIBUTES: attributes,
            ATTR_ICON: icon,
            ATTR_ACTIONS: {
                SERVICE_SET_VALUE: self._set_cycle_time,
            },
        }

        return result

    def _get_cycle_time_left_data(self, _entity_description) -> dict | None:
        calculated_state = self._system_details.calculated_state

        cycle_info = self.aws_data.get(DATA_SECTION_CYCLE_INFO, {})
        cleaning_mode = cycle_info.get(DATA_CYCLE_INFO_CLEANING_MODE, {})

        cycle_time = cleaning_mode.get(DATA_CYCLE_INFO_CLEANING_MODE_DURATION, 0)
        cycle_time_in_seconds = cycle_time * 60

        cycle_start_time_ts = cycle_info.get(
            DATA_CYCLE_INFO_CLEANING_MODE_START_TIME, 0
        )
        cycle_start_time = self._get_date_time_from_timestamp(cycle_start_time_ts)

        now = datetime.now()
        now_ts = now.timestamp()

        expected_cycle_end_time_ts = cycle_time_in_seconds + cycle_start_time_ts
        expected_cycle_end_time = self._get_date_time_from_timestamp(
            expected_cycle_end_time_ts
        )

        state = 0
        seconds_left = 0
        state_hours = None

        if (
            calculated_state == CalculatedState.CLEANING
            and expected_cycle_end_time_ts > now_ts
        ):
            seconds_left = expected_cycle_end_time_ts - now_ts

        if seconds_left > 0:
            state = timedelta(seconds=seconds_left).total_seconds()
            state_hours = int((expected_cycle_end_time - now) / timedelta(hours=1))

        icon = self._get_hour_icon(state_hours)

        result = {
            ATTR_STATE: state,
            ATTR_ATTRIBUTES: {
                ATTR_START_TIME: cycle_start_time,
                ATTR_EXPECTED_END_TIME: expected_cycle_end_time,
            },
            ATTR_ICON: icon,
        }

        return result

    def _get_aws_broker_data(self, _entity_description) -> dict | None:
        is_on = self._aws_client.status == ConnectivityStatus.CONNECTED

        result = {
            ATTR_IS_ON: is_on,
            ATTR_ATTRIBUTES: {ATTR_STATUS: self._aws_client.status},
        }

        return result

    def _get_power_supply_connection_data(self, _entity_description) -> dict | None:
        """
        Return whether the power supply is connected to the Maytronics cloud.

        AWS Broker is Home Assistant's own connection to AWS IoT. This is the
        power supply's, so it can be off while AWS Broker is on. The robot
        itself can be off while this is on.
        """
        is_connected = self.aws_data.get(DATA_SECTION_IS_CONNECTED, {})

        return {ATTR_IS_ON: is_connected.get(DATA_IS_CONNECTED)}

    def _get_robot_error_data(self, entity_description) -> dict | None:
        result = self._get_error_code(entity_description, DATA_SECTION_ROBOT_ERROR)

        return result

    def _get_pws_error_data(self, entity_description) -> dict | None:
        result = self._get_error_code(entity_description, DATA_SECTION_PWS_ERROR)

        return result

    def _get_error_code(self, entity_description, data_section_key) -> dict | None:
        data = self.aws_data

        system_state = data.get(DATA_SECTION_SYSTEM_STATE, {})
        turn_on_count = system_state.get(DATA_SYSTEM_STATE_TURN_ON_COUNT, 0)

        error_section = data.get(data_section_key, {})
        error_code = error_section.get(DATA_ERROR_CODE, 0)
        error_turn_on_count = error_section.get(DATA_ERROR_TURN_ON_COUNT, 0)

        state = 0

        if error_turn_on_count == turn_on_count:
            state = error_code

        icon = entity_description.icon

        if state not in ERROR_CLEAN_CODES:
            icon = f"{icon}-alert"

        result = {ATTR_STATE: state, ATTR_ICON: icon}

        return result

    async def _set_cleaning_mode(
        self, _entity_description: EntityDescription, fan_speed
    ):
        data = self._get_vacuum_data(None)
        attributes = data.get(ATTR_ATTRIBUTES)
        mode = attributes.get(ATTR_MODE)

        _LOGGER.debug(f"Change cleaning mode, State: {mode}, New: {fan_speed}")

        if mode != fan_speed:
            self._aws_client.set_cleaning_mode(fan_speed)

    async def _set_led_mode(self, _entity_description: EntityDescription, option: str):
        _LOGGER.debug(f"Change led mode, New: {option}")

        value = int(option)

        self._aws_client.set_led_mode(value)

    async def _set_led_enabled(self, _entity_description: EntityDescription):
        _LOGGER.debug("Enable LED light")

        self._aws_client.set_led_enabled(True)

    async def _set_led_disabled(self, _entity_description: EntityDescription):
        _LOGGER.debug("Disable LED light")

        self._aws_client.set_led_enabled(False)

    async def _set_led_intensity(
        self, _entity_description: EntityDescription, intensity: int
    ):
        self._aws_client.set_led_intensity(intensity)

    async def _set_cycle_time(
        self, _entity_description: EntityDescription, cycle_time: float
    ):
        # The robot ignores a new cycle time unless it is cleaning or starting up
        if self._system_details.calculated_state not in (
            CalculatedState.CLEANING,
            CalculatedState.INIT,
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="cycle_time_needs_cleaning",
            )

        self._aws_client.set_cycle_time(int(cycle_time))

    async def _reset_filter_indicator(self, _entity_description: EntityDescription):
        _LOGGER.debug("Reset filter bag indicator")

        self._aws_client.reset_filter_indicator()

    def _get_clean_mode_cycle_time_data(self, entity_description) -> dict | None:
        clean_mode = CleanModes(entity_description.key.split("_")[-1])
        state = self.config_manager.get_clean_cycle_time(clean_mode)

        return {
            ATTR_STATE: state,
            ATTR_ACTIONS: {
                SERVICE_SET_VALUE: self._set_clean_mode_cycle_time_data,
            },
        }

    async def _set_clean_mode_cycle_time_data(
        self, entity_description: EntityDescription, cycle_time: int
    ):
        clean_mode = CleanModes(entity_description.key.split("_")[-1])

        await self.config_manager.update_clean_cycle_time(clean_mode, cycle_time)

    async def _pickup(self, _entity_description: EntityDescription):
        _LOGGER.debug("Pickup vacuum")

        self._aws_client.pickup()

    async def _start_cleaning(
        self, _entity_description: EntityDescription, clean_mode: str
    ):
        mode = CleanModes(clean_mode)

        _LOGGER.debug(f"Start cleaning, Mode: {mode}")

        self._aws_client.set_cleaning_mode(mode)

    async def _vacuum_start(self, _entity_description: EntityDescription, _state):
        _LOGGER.debug("Start vacuum")

        data = self._get_vacuum_data(None)
        attributes = data.get(ATTR_ATTRIBUTES)
        mode = attributes.get(ATTR_MODE, CleanModes.REGULAR)

        self._aws_client.set_cleaning_mode(mode)

    async def _vacuum_pause(self, _entity_description: EntityDescription, state):
        is_idle_state = state == VacuumActivity.DOCKED
        _LOGGER.debug(f"Pause vacuum, State: {state}")

        if not is_idle_state:
            self._aws_client.pause()

    async def _exit_joystick_mode(self, _entity_description: EntityDescription):
        _LOGGER.debug("Exit joystick mode")

        if self._system_details.is_manual_mode:
            self._aws_client.exit_joystick_mode()

        else:
            _LOGGER.error(
                "Robot cannot exit from joystick mode, "
                f"Manual Mode: {self._system_details.is_manual_mode}, "
                f"State: {self._system_details.vacuum_state}"
            )

    async def _set_joystick_mode(
        self, _entity_description: EntityDescription, activity: str
    ):
        _LOGGER.debug("Set joystick mode")

        if self._system_details.is_active or self._system_details.is_manual_mode:
            direction = JoystickDirection(activity)

            self._aws_client.set_joystick_mode(direction)

        else:
            _LOGGER.error(
                "Robot cannot be set to joystick mode, "
                f"State: {self._system_details.vacuum_state}"
            )

    def _set_system_status_details(self):
        updated = self._system_details.update(self.aws_data)

        if updated:
            self._can_load_components = True

            _LOGGER.debug(
                f"System status recalculated, "
                f"Calculated State: {self._system_details.calculated_state}, "
                f"Main Unit State: {self._system_details.power_unit_state}, "
                f"Robot State: {self._system_details.robot_state}"
            )

    @staticmethod
    def _get_date_time_from_timestamp(timestamp):
        result = datetime.fromtimestamp(timestamp)

        return result

    @staticmethod
    def _get_hour_icon(current_hour: int | None) -> str:
        if current_hour is None:
            icon = CLOCK_HOURS_NONE

        else:
            if current_hour > 11:
                current_hour = current_hour - 12

            if current_hour >= len(CLOCK_HOURS_TEXT):
                current_hour = 0

            hour_text = CLOCK_HOURS_TEXT[current_hour]
            icon = "".join([CLOCK_HOURS_ICON, hour_text])

        return icon
