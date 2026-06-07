from dataclasses import dataclass

from app.db.models import CityCode, CurrencyCode


@dataclass(frozen=True)
class CityMarketConfig:
    code: CityCode
    name: str
    country: str
    currency: CurrencyCode
    timezone: str
    macro_profile: dict[str, object]
    zoning_profile: dict[str, object]
    transaction_profile: dict[str, object]
    demand_profile: dict[str, object]
    risk_profile: dict[str, object]
    neighborhood_taxonomy: tuple[str, ...]
    property_types: tuple[str, ...]
    benchmark_profile: dict[str, object]
    simulation_profile: dict[str, object]
    strategic_notes: tuple[str, ...]
    opportunity_price_range: tuple[int, int]
    neighborhoods: tuple[dict[str, object], ...]
    asset_rules: tuple[dict[str, object], ...]
    macro_scenarios: tuple[dict[str, object], ...]
