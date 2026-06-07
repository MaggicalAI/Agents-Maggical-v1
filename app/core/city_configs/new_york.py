from app.core.city_configs.base import CityMarketConfig
from app.db.models import CityCode, CurrencyCode

NEW_YORK_CONFIG = CityMarketConfig(
    code=CityCode.NEW_YORK,
    name="New York",
    country="United States",
    currency=CurrencyCode.USD,
    timezone="America/New_York",
    macro_profile={
        "inflation_regime": "moderating",
        "rates_bias": "restrictive",
        "employment_strength": "strong",
        "benchmark_trend": "mixed",
        "capital_market_depth": "deep",
        "rent_growth_bias": "selective_positive",
    },
    zoning_profile={
        "density": "high",
        "land_use_complexity": "high",
        "entitlement_friction": "high",
        "rezoning_probability": "corridor_specific",
        "permit_velocity": "slow_variable",
    },
    transaction_profile={
        "closing_speed_days": 75,
        "fee_profile": "high",
        "tax_burden": "high",
        "broker_competition": "high",
        "financing_friction": "medium",
    },
    demand_profile={
        "residential": "durable",
        "commercial": "selective",
        "industrial": "steady",
        "luxury_condo": "cyclical",
        "rental_tightness": "high",
    },
    risk_profile={
        "regulatory": "medium",
        "political": "medium",
        "financing": "medium",
        "climate": "medium_high",
        "rent_regulation_sensitivity": "high",
    },
    neighborhood_taxonomy=("Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"),
    property_types=("land", "residential", "commercial", "industrial", "mixed_use", "rental"),
    benchmark_profile={
        "base_yield_band": [0.03, 0.07],
        "base_appreciation_band": [0.02, 0.10],
        "volatility_band": [0.14, 0.32],
    },
    simulation_profile={
        "target_agent_count": 100,
        "daily_opportunity_target": 500,
        "competition_intensity": "high",
        "recommended_leverage_band": [1.0, 1.8],
        "opportunity_price_range": [900000, 18000000],
    },
    strategic_notes=(
        "Scarcity and regulation should materially affect land and redevelopment plays.",
        "Rental demand remains structurally important for income-focused agents.",
        "Commercial decisions should reflect uneven office recovery and resilient mixed-use corridors.",
    ),
    opportunity_price_range=(900_000, 18_000_000),
)
