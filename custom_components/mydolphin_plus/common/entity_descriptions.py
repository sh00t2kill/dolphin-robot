from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntityDescription,
)
from homeassistant.components.button import ButtonEntityDescription
from homeassistant.components.light import LightEntityDescription
from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.components.remote import RemoteEntityDescription, RemoteEntityFeature
from homeassistant.components.select import SelectEntityDescription
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.components.vacuum import (
    StateVacuumEntityDescription,
    VacuumEntityFeature,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS,
    EntityCategory,
    Platform,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.helpers.entity import EntityDescription
from homeassistant.util import slugify

from .clean_modes import (
    CleanModes,
    get_clean_mode_cycle_time_key,
    get_clean_mode_cycle_time_name,
)
from .consts import (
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
    DYNAMIC_DESCRIPTION_TEMPERATURE,
    ICON_LED_MODES,
    VACUUM_FEATURES,
)
from .joystick_direction import JoystickDirection
from .robot_family import RobotFamily


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusEntityDescription(EntityDescription):
    platform: Platform | None = None
    supported_robot: RobotFamily = RobotFamily.ALL
    power_supply: bool = False
    # Stays available while the power supply is offline
    available_offline: bool = False


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusVacuumEntityDescription(
    StateVacuumEntityDescription, MyDolphinPlusEntityDescription
):
    """A class that describes vacuum entities."""

    platform: Platform | None = Platform.VACUUM
    features: VacuumEntityFeature = VacuumEntityFeature(0)


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusRemoteEntityDescription(
    RemoteEntityDescription, MyDolphinPlusEntityDescription
):
    """A class that describes vacuum entities."""

    platform: Platform | None = Platform.REMOTE
    features: RemoteEntityFeature = RemoteEntityFeature(0)
    activity_list: list[str] = ()


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusBinarySensorEntityDescription(
    BinarySensorEntityDescription, MyDolphinPlusEntityDescription
):
    platform: Platform | None = Platform.BINARY_SENSOR
    on_value: str | bool | None = None
    attributes: list[str] | None = None


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusSensorEntityDescription(
    SensorEntityDescription, MyDolphinPlusEntityDescription
):
    platform: Platform | None = Platform.SENSOR


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusButtonEntityDescription(
    ButtonEntityDescription, MyDolphinPlusEntityDescription
):
    platform: Platform | None = Platform.BUTTON


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusSelectEntityDescription(
    SelectEntityDescription, MyDolphinPlusEntityDescription
):
    platform: Platform | None = Platform.SELECT


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusNumberEntityDescription(
    NumberEntityDescription, MyDolphinPlusEntityDescription
):
    platform: Platform | None = Platform.NUMBER


@dataclass(frozen=True, kw_only=True)
class MyDolphinPlusLightEntityDescription(
    LightEntityDescription, MyDolphinPlusEntityDescription
):
    platform: Platform | None = Platform.LIGHT


ENTITY_DESCRIPTIONS: list[MyDolphinPlusEntityDescription] = [
    MyDolphinPlusVacuumEntityDescription(
        key=slugify(DATA_KEY_VACUUM),
        name="",
        features=VACUUM_FEATURES,
        translation_key=slugify(DATA_KEY_VACUUM),
    ),
    MyDolphinPlusRemoteEntityDescription(
        key=slugify(DATA_KEY_REMOTE),
        name="",
        features=RemoteEntityFeature.ACTIVITY,
        activity_list=list(JoystickDirection),
        translation_key=slugify(DATA_KEY_REMOTE),
    ),
    MyDolphinPlusButtonEntityDescription(
        key=slugify(DATA_KEY_REFRESH_TEMPERATURE),
        name=DATA_KEY_REFRESH_TEMPERATURE,
        icon="mdi:refresh",
        supported_robot=RobotFamily.M700,
        translation_key=slugify(DATA_KEY_REFRESH_TEMPERATURE),
    ),
    MyDolphinPlusLightEntityDescription(
        key=slugify(DATA_KEY_LED),
        name=DATA_KEY_LED,
        entity_category=EntityCategory.CONFIG,
        translation_key=slugify(DATA_KEY_LED),
    ),
    MyDolphinPlusSelectEntityDescription(
        key=slugify(DATA_KEY_LED_MODE),
        name=DATA_KEY_LED_MODE,
        options=list(ICON_LED_MODES.keys()),
        entity_category=EntityCategory.CONFIG,
        translation_key=slugify(DATA_KEY_LED_MODE),
    ),
    MyDolphinPlusNumberEntityDescription(
        key=slugify(DATA_KEY_LED_INTENSITY),
        name=DATA_KEY_LED_INTENSITY,
        native_min_value=0,
        native_max_value=100,
        entity_category=EntityCategory.CONFIG,
        native_unit_of_measurement=PERCENTAGE,
        translation_key=slugify(DATA_KEY_LED_INTENSITY),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_STATUS),
        name=DATA_KEY_STATUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_STATUS),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_RSSI),
        name=DATA_KEY_RSSI,
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS,
        translation_key=slugify(DATA_KEY_RSSI),
        power_supply=True,
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_NETWORK_NAME),
        name=DATA_KEY_NETWORK_NAME,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_NETWORK_NAME),
        power_supply=True,
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_CLEAN_MODE),
        name=DATA_KEY_CLEAN_MODE,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_CLEAN_MODE),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_POWER_SUPPLY_STATUS),
        name=DATA_KEY_POWER_SUPPLY_STATUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_POWER_SUPPLY_STATUS),
        power_supply=True,
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_ROBOT_STATUS),
        name=DATA_KEY_ROBOT_STATUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_ROBOT_STATUS),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_ROBOT_TYPE),
        name=DATA_KEY_ROBOT_TYPE,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_ROBOT_TYPE),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_CYCLE_COUNT),
        name=DATA_KEY_CYCLE_COUNT,
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        translation_key=slugify(DATA_KEY_CYCLE_COUNT),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_FILTER_STATUS),
        name=DATA_KEY_FILTER_STATUS,
        translation_key=slugify(DATA_KEY_FILTER_STATUS),
    ),
    MyDolphinPlusButtonEntityDescription(
        key=slugify(DATA_KEY_RESET_FILTER_INDICATOR),
        name=DATA_KEY_RESET_FILTER_INDICATOR,
        icon="mdi:filter-check",
        entity_category=EntityCategory.CONFIG,
        translation_key=slugify(DATA_KEY_RESET_FILTER_INDICATOR),
    ),
    MyDolphinPlusNumberEntityDescription(
        key=slugify(DATA_KEY_CYCLE_TIME),
        name=DATA_KEY_CYCLE_TIME,
        device_class=NumberDeviceClass.DURATION,
        native_min_value=1,
        native_max_value=600,
        native_step=1,
        mode=NumberMode.BOX,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        translation_key=slugify(DATA_KEY_CYCLE_TIME),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_CYCLE_TIME_LEFT),
        name=DATA_KEY_CYCLE_TIME_LEFT,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        # The frontend rounds hours to this many places before showing
        # hours and minutes, so 3 places keeps the minutes right
        suggested_display_precision=3,
        translation_key=slugify(DATA_KEY_CYCLE_TIME_LEFT),
    ),
    MyDolphinPlusBinarySensorEntityDescription(
        key=slugify(DATA_KEY_AWS_BROKER),
        name=DATA_KEY_AWS_BROKER,
        icon="mdi:aws",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_AWS_BROKER),
        power_supply=True,
        available_offline=True,
    ),
    MyDolphinPlusBinarySensorEntityDescription(
        key=slugify(DATA_KEY_POWER_SUPPLY_CONNECTION),
        name=DATA_KEY_POWER_SUPPLY_CONNECTION,
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_POWER_SUPPLY_CONNECTION),
        power_supply=True,
        available_offline=True,
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_ROBOT_ERROR),
        name=DATA_KEY_ROBOT_ERROR,
        icon="mdi:robot-vacuum-variant",
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_ROBOT_ERROR),
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DATA_KEY_PWS_ERROR),
        name=DATA_KEY_PWS_ERROR,
        icon="mdi:water-boiler",
        entity_category=EntityCategory.DIAGNOSTIC,
        translation_key=slugify(DATA_KEY_PWS_ERROR),
        power_supply=True,
    ),
    MyDolphinPlusSensorEntityDescription(
        key=slugify(DYNAMIC_DESCRIPTION_TEMPERATURE),
        name=DYNAMIC_DESCRIPTION_TEMPERATURE.capitalize(),
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        supported_robot=RobotFamily.M700,
        translation_key=slugify(DYNAMIC_DESCRIPTION_TEMPERATURE),
    ),
]

for clean_mode in list(CleanModes):
    mode = CleanModes(clean_mode)
    name = get_clean_mode_cycle_time_name(mode)
    key = get_clean_mode_cycle_time_key(mode)

    ENTITY_DESCRIPTIONS.append(
        MyDolphinPlusNumberEntityDescription(
            key=key,
            name=name,
            native_min_value=1,
            native_max_value=600,
            native_step=1,
            mode=NumberMode.BOX,
            entity_category=EntityCategory.CONFIG,
            native_unit_of_measurement=UnitOfTime.MINUTES,
            translation_key=key,
        )
    )


def get_entity_descriptions(
    platform: Platform,
    robot_family: RobotFamily | None,
    family_missing: bool = False,
) -> list[MyDolphinPlusEntityDescription]:
    result = [
        entity_description
        for entity_description in ENTITY_DESCRIPTIONS
        if entity_description.platform == platform
        and (
            entity_description.supported_robot == RobotFamily.ALL
            or entity_description.supported_robot == robot_family
            or (
                family_missing
                and entity_description.supported_robot == RobotFamily.M700
            )
        )
    ]

    return result
