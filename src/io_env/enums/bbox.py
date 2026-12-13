"""IO_ENV の列挙体。"""

from enum import IntEnum

class BoundingBoxSetting(IntEnum):
    """中央BBOXの割合と最小寸法。"""

    CENTER_WIDTH_PERCENT = 25
    CENTER_HEIGHT_PERCENT = 25
    PERCENTAGE_BASE = 100
    MINIMUM_SIZE_PX = 1
