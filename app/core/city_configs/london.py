from app.core.city_configs.base import CityMarketConfig
from app.db.models import CityCode, CurrencyCode

LONDON_CONFIG = CityMarketConfig(
    code=CityCode.LONDON,
    name="London",
    country="United Kingdom",
    currency=CurrencyCode.GBP,
    timezone="Europe/London",
    macro_profile={
        "inflation_regime": "sticky",
        "rates_bias": "restrictive",
        "employment_strength": "stable",
        "benchmark_trend": "cautious_growth",
        "capital_market_depth": "deep_international",
        "rent_growth_bias": "constrained_supply_supportive",
    },
    zoning_profile={
        "density": "high",
        "land_use_complexity": "high",
        "entitlement_friction": "medium_high",
        "heritage_constraint": "material",
        "permit_velocity": "slow_deliberative",
    },
    transaction_profile={
        "closing_speed_days": 68,
        "fee_profile": "medium_high",
        "tax_burden": "medium_high",
        "broker_competition": "high",
        "financing_friction": "medium",
    },
    demand_profile={
        "residential": "durable",
        "commercial": "selective",
        "industrial": "tight_supply",
        "prime_central": "global_capital_sensitive",
        "build_to_rent": "structurally_supported",
    },
    risk_profile={
        "regulatory": "medium",
        "political": "medium",
        "financing": "medium",
        "planning_delay": "high",
        "tax_policy_sensitivity": "medium_high",
    },
    neighborhood_taxonomy=("City Fringe", "Canary Wharf", "West End", "South Bank", "Stratford"),
    property_types=("land", "residential", "commercial", "industrial", "mixed_use", "rental"),
    benchmark_profile={
        "base_yield_band": [0.028, 0.068],
        "base_appreciation_band": [0.018, 0.085],
        "volatility_band": [0.12, 0.28],
    },
    simulation_profile={
        "target_agent_count": 100,
        "daily_opportunity_target": 500,
        "competition_intensity": "medium_high",
        "recommended_leverage_band": [1.0, 1.7],
        "opportunity_price_range": [750000, 14500000],
    },
    strategic_notes=(
        "Planning friction should strongly affect land and redevelopment logic.",
        "International capital appetite should influence prime asset competition.",
        "Income-oriented agents should prefer rental and industrial opportunities when risk is moderate.",
    ),
    opportunity_price_range=(750_000, 14_500_000),
)
