from app.core.city_configs.base import CityMarketConfig
from app.core.city_configs.london import LONDON_CONFIG
from app.core.city_configs.new_york import NEW_YORK_CONFIG
from app.core.city_configs.tel_aviv import TEL_AVIV_CONFIG
from app.db.models import CityCode

CITY_MARKET_CONFIGS: dict[CityCode, CityMarketConfig] = {
    NEW_YORK_CONFIG.code: NEW_YORK_CONFIG,
    LONDON_CONFIG.code: LONDON_CONFIG,
    TEL_AVIV_CONFIG.code: TEL_AVIV_CONFIG,
}

__all__ = [
    "CITY_MARKET_CONFIGS",
    "CityMarketConfig",
]
