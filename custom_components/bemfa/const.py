"""Constants for the bemfa integration."""

from enum import StrEnum
from typing import Final

DOMAIN: Final = "bemfa"

# #### Config ####
CONF_UID: Final = "uid"

OPTIONS_CONFIG: Final = "config"
OPTIONS_SELECT: Final = "select"
OPTIONS_CATEGORY: Final = "category"

OPTIONS_NAME: Final = "name"

OPTIONS_TEMPERATURE: Final = "temperature"
OPTIONS_HUMIDITY: Final = "humidity"
OPTIONS_ILLUMINANCE: Final = "illuminance"
OPTIONS_PM25: Final = "pm25"
OPTIONS_CO2: Final = "co2"

OPTIONS_FAN_SPEED_0_VALUE: Final = "fan_speed_0_value"
OPTIONS_FAN_SPEED_1_VALUE: Final = "fan_speed_1_value"
OPTIONS_FAN_SPEED_2_VALUE: Final = "fan_speed_2_value"
OPTIONS_FAN_SPEED_3_VALUE: Final = "fan_speed_3_value"
OPTIONS_FAN_SPEED_4_VALUE: Final = "fan_speed_4_value"
OPTIONS_FAN_SPEED_5_VALUE: Final = "fan_speed_5_value"

OPTIONS_SWING_OFF_VALUE: Final = "swing_off_value"
OPTIONS_SWING_HORIZONTAL_VALUE: Final = "swing_horizontal_value"
OPTIONS_SWING_VERTICAL_VALUE: Final = "swing_vertical_value"
OPTIONS_SWING_BOTH_VALUE: Final = "swing_both_value"

# #### Sync categories ####
CATEGORY_ALL: Final = "all"
CATEGORY_OTHER: Final = "other"

# sync type key: (sort order, Chinese label, English label)
SYNC_CATEGORIES: Final = {
    "switch": (10, "开关与设备", "Switches & Devices"),
    "light": (20, "灯光", "Lights"),
    "fan": (30, "风扇", "Fans"),
    "climate": (40, "空调与温控", "Climate"),
    "cover": (50, "窗帘与卷帘", "Covers"),
    "sensor": (60, "区域环境传感器", "Area Sensors"),
    "binary_sensor": (70, "二元传感器", "Binary Sensors"),
    "camera": (80, "摄像头", "Cameras"),
    "lock": (90, "门锁", "Locks"),
    "media_player": (100, "媒体播放器", "Media Players"),
    "vacuum": (110, "扫地机", "Vacuums"),
    "scene": (120, "场景", "Scenes"),
    "automation": (125, "自动化", "Automations"),
    "group": (130, "分组", "Groups"),
}


def category_label(key: str) -> str:
    """Return localized category label for a sync category key."""
    if key == CATEGORY_OTHER:
        return "其他（未识别）"
    entry = SYNC_CATEGORIES.get(key)
    return entry[1] if entry else key


def category_order(key: str) -> int:
    """Return sort order for a sync category key."""
    entry = SYNC_CATEGORIES.get(key)
    return entry[0] if entry else 900


# #### MQTT ####
class TopicSuffix(StrEnum):
    """Suffix for bemfa MQTT topic"""

    LIGHT = "002"
    FAN = "003"
    SENSOR = "004"
    CLIMATE = "005"
    SWITCH = "006"
    COVER = "009"


MQTT_HOST: Final = "bemfa.com"
MQTT_PORT: Final = 9501
MQTT_KEEPALIVE: Final = 600
TOPIC_PUBLISH: Final = "{topic}/set"
TOPIC_PREFIX: Final = "hass"
TOPIC_PING: Final = f"{TOPIC_PREFIX}ping"
INTERVAL_PING_SEND = 30  # send ping msg every 30s
INTERVAL_PING_RECEIVE = 20  # detect a ping lost in 20s after a ping message send
MAX_PING_LOST = 3  # reconnect to mqtt server when 3 continous ping losts detected
MSG_SEPARATOR: Final = "#"
MSG_ON: Final = "on"
MSG_OFF: Final = "off"
MSG_PAUSE: Final = "pause"  # for covers
MSG_SPEED_COUNT: Final = 4  # for fans, 4 speed supported at most

# #### Service Api ####
HTTP_BASE_URL: Final = f"https://api.{MQTT_HOST}/api/"
FETCH_TOPICS_URL: Final = "https://api.bemfa.com/api/device/v1/topic/?uid={uid}&type=2"
CREATE_TOPIC_URL: Final = f"{HTTP_BASE_URL}user/addtopic/"
RENAME_TOPIC_URL: Final = f"{HTTP_BASE_URL}device/v1/topic/name/"
DEL_TOPIC_URL: Final = f"{HTTP_BASE_URL}user/deltopic/"
