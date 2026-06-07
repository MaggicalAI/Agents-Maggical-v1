from app.core.city_configs.base import CityMarketConfig
from app.db.models import CityCode, CurrencyCode

TEL_AVIV_CONFIG = CityMarketConfig(
    code=CityCode.TEL_AVIV,
    name="Tel Aviv",
    country="Israel",
    currency=CurrencyCode.ILS,
    timezone="Asia/Jerusalem",
    macro_profile={
        "inflation_regime": "volatile",
        "rates_bias": "tightening_sensitive",
        "employment_strength": "strong_tech_weight",
        "benchmark_trend": "supply_constrained",
        "capital_market_depth": "regional_concentrated",
        "rent_growth_bias": "supply_driven_positive",
    },
    zoning_profile={
        "density": "medium_high",
        "land_use_complexity": "high",
        "entitlement_friction": "high",
        "urban_renewal_dependence": "material",
        "permit_velocity": "slow_variable",
    },
    transaction_profile={
        "closing_speed_days": 82,
        "fee_profile": "medium",
        "tax_burden": "medium_high",
        "broker_competition": "medium",
        "financing_friction": "medium_high",
    },
    demand_profile={
        "residential": "tight_supply",
        "commercial": "volatile",
        "industrial": "targeted",
        "luxury_coastal": "capital_sensitive",
        "urban_core_rental": "structurally_strong",
    },
    risk_profile={
        "regulatory": "medium_high",
        "political": "high",
        "financing": "medium",
        "security_shock_sensitivity": "high",
        "construction_cost_pressure": "high",
    },
    neighborhood_taxonomy=("Old North", "Florentin", "Rothschild", "Jaffa", "Ramat Aviv"),
    property_types=("land", "residential", "commercial", "industrial", "mixed_use", "rental"),
    benchmark_profile={
        "base_yield_band": [0.025, 0.062],
        "base_appreciation_band": [0.025, 0.12],
        "volatility_band": [0.16, 0.38],
    },
    simulation_profile={
        "target_agent_count": 100,
        "daily_opportunity_target": 500,
        "competition_intensity": "high",
        "recommended_leverage_band": [1.0, 1.6],
        "opportunity_price_range": [2800000, 24000000],
    },
    strategic_notes=(
        "Supply scarcity should significantly affect residential and mixed-use pricing pressure.",
        "Political and security risk should meaningfully impact confidence and investigation rates.",
        "Redevelopment and renewal logic should matter for land and renovation-oriented agents.",
    ),
    opportunity_price_range=(2_800_000, 24_000_000),
)
