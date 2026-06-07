from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.city_configs import CITY_MARKET_CONFIGS
from app.db.models import (
    AgentProfile,
    AssetOpportunity,
    AssetType,
    CityAssetRule,
    CityMacroScenario,
    CityModel,
    CityNeighborhood,
    DecisionAction,
    MacroScenarioName,
    PortfolioState,
    StrategyType,
)

STRATEGY_CATALOG: tuple[dict[str, object], ...] = (
    {
        "strategy_type": StrategyType.VALUE,
        "label": "Value Hunter",
        "risk_tolerance": Decimal("0.4500"),
        "leverage_limit": Decimal("1.40"),
        "hold_period_days": 720,
        "target_asset_types": [AssetType.RESIDENTIAL.value, AssetType.COMMERCIAL.value],
    },
    {
        "strategy_type": StrategyType.GROWTH,
        "label": "Growth Allocator",
        "risk_tolerance": Decimal("0.7000"),
        "leverage_limit": Decimal("1.60"),
        "hold_period_days": 540,
        "target_asset_types": [AssetType.LAND.value, AssetType.MIXED_USE.value],
    },
    {
        "strategy_type": StrategyType.INCOME,
        "label": "Yield Collector",
        "risk_tolerance": Decimal("0.3500"),
        "leverage_limit": Decimal("1.20"),
        "hold_period_days": 1080,
        "target_asset_types": [AssetType.RENTAL.value, AssetType.RESIDENTIAL.value],
    },
    {
        "strategy_type": StrategyType.OPPORTUNISTIC,
        "label": "Opportunistic Builder",
        "risk_tolerance": Decimal("0.7800"),
        "leverage_limit": Decimal("1.90"),
        "hold_period_days": 360,
        "target_asset_types": [AssetType.LAND.value, AssetType.COMMERCIAL.value, AssetType.MIXED_USE.value],
    },
    {
        "strategy_type": StrategyType.DEVELOPMENT,
        "label": "Urban Developer",
        "risk_tolerance": Decimal("0.6800"),
        "leverage_limit": Decimal("1.80"),
        "hold_period_days": 900,
        "target_asset_types": [AssetType.LAND.value, AssetType.MIXED_USE.value, AssetType.COMMERCIAL.value],
    },
    {
        "strategy_type": StrategyType.CORE_PLUS,
        "label": "Core Plus Operator",
        "risk_tolerance": Decimal("0.5200"),
        "leverage_limit": Decimal("1.30"),
        "hold_period_days": 820,
        "target_asset_types": [AssetType.RESIDENTIAL.value, AssetType.COMMERCIAL.value, AssetType.INDUSTRIAL.value],
    },
)

ASSET_TYPE_ORDER: tuple[AssetType, ...] = tuple(asset_type for asset_type in AssetType)


def seed_reference_data(session: Session) -> None:
    for config in CITY_MARKET_CONFIGS.values():
        city = session.scalar(select(CityModel).where(CityModel.code == config.code))
        if city is None:
            city = CityModel(
                code=config.code,
                name=config.name,
                country=config.country,
                currency=config.currency,
                timezone=config.timezone,
                macro_profile=config.macro_profile,
                zoning_profile=config.zoning_profile,
                transaction_profile=config.transaction_profile,
                demand_profile=config.demand_profile,
                risk_profile=config.risk_profile,
                neighborhood_taxonomy=list(config.neighborhood_taxonomy),
                property_types=list(config.property_types),
                benchmark_profile=config.benchmark_profile,
                simulation_profile=config.simulation_profile,
                strategic_notes=list(config.strategic_notes),
                is_active=True,
            )
            session.add(city)
            session.flush()
        else:
            city.name = config.name
            city.country = config.country
            city.currency = config.currency
            city.timezone = config.timezone
            city.macro_profile = config.macro_profile
            city.zoning_profile = config.zoning_profile
            city.transaction_profile = config.transaction_profile
            city.demand_profile = config.demand_profile
            city.risk_profile = config.risk_profile
            city.neighborhood_taxonomy = list(config.neighborhood_taxonomy)
            city.property_types = list(config.property_types)
            city.benchmark_profile = config.benchmark_profile
            city.simulation_profile = config.simulation_profile
            city.strategic_notes = list(config.strategic_notes)
            city.is_active = True

        _ensure_neighborhoods(session, city, config.neighborhoods)
        _ensure_asset_rules(session, city, config.asset_rules)
        _ensure_macro_scenarios(session, city, config.macro_scenarios)
        _ensure_agents(session, city)
        _ensure_opportunities(
            session,
            city,
            target_count=int(config.simulation_profile.get("daily_opportunity_target", 500)),
        )

    session.commit()


def _ensure_agents(session: Session, city: CityModel, target_count: int = 100) -> None:
    existing_count = session.scalar(select(func.count(AgentProfile.id)).where(AgentProfile.city_id == city.id)) or 0
    if existing_count and existing_count >= target_count:
        return

    rng = random.Random(f"{city.code.value}-agents")
    now = datetime.now(timezone.utc)
    base_count = existing_count or 0
    for index in range(base_count, target_count):
        strategy = STRATEGY_CATALOG[index % len(STRATEGY_CATALOG)]
        starting_capital = _random_capital(rng, city.code.value)
        agent = AgentProfile(
            city_id=city.id,
            external_id=f"{city.code.value}-agent-{index + 1:03d}",
            name=f"{city.name} {strategy['label']} {index + 1:03d}",
            strategy_type=strategy["strategy_type"],
            base_currency=city.currency,
            starting_capital=starting_capital,
            current_capital=starting_capital,
            risk_tolerance=strategy["risk_tolerance"],
            leverage_limit=strategy["leverage_limit"],
            hold_period_days=strategy["hold_period_days"],
            target_asset_types=strategy["target_asset_types"],
            profile={
                "preferred_actions": [
                    DecisionAction.BUY.value,
                    DecisionAction.HOLD.value,
                    DecisionAction.INVESTIGATE.value,
                ],
                "city_bias": city.code.value,
                "style_label": strategy["label"],
            },
            is_active=True,
        )
        session.add(agent)
        session.flush()

        portfolio = PortfolioState(
            agent_id=agent.id,
            cash_balance=starting_capital,
            deployed_capital=Decimal("0.00"),
            current_value=starting_capital,
            realized_pnl=Decimal("0.00"),
            unrealized_pnl=Decimal("0.00"),
            performance_score=Decimal("50.0000"),
            decision_quality_score=Decimal("50.0000"),
            as_of=now,
        )
        session.add(portfolio)


def _ensure_neighborhoods(session: Session, city: CityModel, neighborhoods: tuple[dict[str, object], ...]) -> None:
    for item in neighborhoods:
        slug = _slugify(str(item["name"]))
        neighborhood = session.scalar(
            select(CityNeighborhood).where(CityNeighborhood.city_id == city.id, CityNeighborhood.slug == slug)
        )
        payload = {
            "name": str(item["name"]),
            "slug": slug,
            "district": item.get("district"),
            "demand_score": _decimal(item["demand_score"]),
            "supply_constraint_score": _decimal(item["supply_constraint_score"]),
            "liquidity_score": _decimal(item["liquidity_score"]),
            "regulatory_friction_score": _decimal(item["regulatory_friction_score"]),
            "price_index": _decimal(item["price_index"]),
            "rent_growth_bias": _decimal(item["rent_growth_bias"]),
            "development_intensity": _decimal(item["development_intensity"]),
            "primary_asset_types": list(item.get("primary_asset_types", [])),
            "demand_drivers": list(item.get("demand_drivers", [])),
            "risk_notes": dict(item.get("risk_notes", {})),
            "is_active": True,
        }
        if neighborhood is None:
            session.add(CityNeighborhood(city_id=city.id, **payload))
        else:
            for key, value in payload.items():
                setattr(neighborhood, key, value)
    session.flush()


def _ensure_asset_rules(session: Session, city: CityModel, asset_rules: tuple[dict[str, object], ...]) -> None:
    for item in asset_rules:
        asset_type = AssetType(str(item["asset_type"]))
        rule = session.scalar(
            select(CityAssetRule).where(CityAssetRule.city_id == city.id, CityAssetRule.asset_type == asset_type)
        )
        payload = {
            "asset_type": asset_type,
            "acquisition_friction_score": _decimal(item["acquisition_friction_score"]),
            "zoning_friction_score": _decimal(item["zoning_friction_score"]),
            "transaction_tax_rate": _decimal(item["transaction_tax_rate"]),
            "closing_days_min": int(item["closing_days_min"]),
            "closing_days_max": int(item["closing_days_max"]),
            "base_yield_min": _decimal(item["base_yield_min"]),
            "base_yield_max": _decimal(item["base_yield_max"]),
            "appreciation_min": _decimal(item["appreciation_min"]),
            "appreciation_max": _decimal(item["appreciation_max"]),
            "liquidity_baseline": _decimal(item["liquidity_baseline"]),
            "risk_baseline": _decimal(item["risk_baseline"]),
            "leverage_max": _decimal(item["leverage_max"]),
            "renovation_uplift": _decimal(item["renovation_uplift"]),
            "regulatory_notes": dict(item.get("regulatory_notes", {})),
            "is_active": True,
        }
        if rule is None:
            session.add(CityAssetRule(city_id=city.id, **payload))
        else:
            for key, value in payload.items():
                setattr(rule, key, value)
    session.flush()


def _ensure_macro_scenarios(session: Session, city: CityModel, scenarios: tuple[dict[str, object], ...]) -> None:
    for item in scenarios:
        scenario_name = MacroScenarioName(str(item["name"]))
        scenario = session.scalar(
            select(CityMacroScenario).where(CityMacroScenario.city_id == city.id, CityMacroScenario.name == scenario_name)
        )
        payload = {
            "name": scenario_name,
            "interest_rate_pressure": _decimal(item["interest_rate_pressure"]),
            "capital_availability": _decimal(item["capital_availability"]),
            "construction_cost_pressure": _decimal(item["construction_cost_pressure"]),
            "employment_momentum": _decimal(item["employment_momentum"]),
            "political_risk": _decimal(item["political_risk"]),
            "currency_volatility": _decimal(item["currency_volatility"]),
            "demand_multiplier": _decimal(item["demand_multiplier"]),
            "supply_pressure": _decimal(item["supply_pressure"]),
            "probability_weight": _decimal(item["probability_weight"]),
            "scenario_notes": dict(item.get("scenario_notes", {})),
            "is_active": True,
        }
        if scenario is None:
            session.add(CityMacroScenario(city_id=city.id, **payload))
        else:
            for key, value in payload.items():
                setattr(scenario, key, value)
    session.flush()


def _ensure_opportunities(session: Session, city: CityModel, target_count: int = 500) -> None:
    existing_count = session.scalar(select(func.count(AssetOpportunity.id)).where(AssetOpportunity.city_id == city.id)) or 0
    if existing_count and existing_count >= target_count:
        return

    rng = random.Random(f"{city.code.value}-opportunities")
    neighborhoods = list(
        session.scalars(
            select(CityNeighborhood)
            .where(CityNeighborhood.city_id == city.id, CityNeighborhood.is_active.is_(True))
            .order_by(CityNeighborhood.name)
        )
    )
    asset_rules = {
        rule.asset_type: rule
        for rule in session.scalars(
            select(CityAssetRule).where(CityAssetRule.city_id == city.id, CityAssetRule.is_active.is_(True))
        )
    }
    min_price, max_price = city.simulation_profile.get("opportunity_price_range", city.benchmark_profile.get("price_range", [])) or (0, 0)
    if not min_price or not max_price:
        config = CITY_MARKET_CONFIGS[city.code]
        min_price, max_price = config.opportunity_price_range
    base_count = existing_count or 0
    for index in range(base_count, target_count):
        asset_type = ASSET_TYPE_ORDER[index % len(ASSET_TYPE_ORDER)]
        rule = asset_rules.get(asset_type)
        neighborhood = neighborhoods[index % len(neighborhoods)] if neighborhoods else None
        asking_price = Decimal(str(rng.randint(min_price, max_price)))
        projected_yield = _random_decimal_between(
            rng,
            rule.base_yield_min if rule else Decimal("0.0250"),
            rule.base_yield_max if rule else Decimal("0.1100"),
        )
        projected_appreciation = _random_decimal_between(
            rng,
            rule.appreciation_min if rule else Decimal("0.0200"),
            rule.appreciation_max if rule else Decimal("0.1400"),
        )
        neighborhood_liquidity = neighborhood.liquidity_score if neighborhood else Decimal("0.6000")
        neighborhood_risk = neighborhood.regulatory_friction_score if neighborhood else Decimal("0.5000")
        liquidity_score = min(
            Decimal("1.0000"),
            ((rule.liquidity_baseline if rule else Decimal("0.6000")) * Decimal("0.70"))
            + (neighborhood_liquidity * Decimal("0.30")),
        ).quantize(Decimal("0.0001"))
        risk_score = min(
            Decimal("1.0000"),
            ((rule.risk_baseline if rule else Decimal("0.5000")) * Decimal("0.70"))
            + (neighborhood_risk * Decimal("0.30")),
        ).quantize(Decimal("0.0001"))
        opportunity_score = (projected_yield * Decimal("160")) + (projected_appreciation * Decimal("180")) + (
            liquidity_score * Decimal("22")
        ) - (risk_score * Decimal("14"))
        opportunity = AssetOpportunity(
            city_id=city.id,
            neighborhood_id=neighborhood.id if neighborhood else None,
            external_ref=f"{city.code.value}-opp-{index + 1:03d}",
            title=f"{city.name} {asset_type.value.replace('_', ' ').title()} Opportunity {index + 1:03d}",
            asset_type=asset_type,
            neighborhood=neighborhood.name if neighborhood else None,
            currency=city.currency,
            asking_price=asking_price,
            projected_yield=projected_yield,
            projected_appreciation=projected_appreciation,
            liquidity_score=liquidity_score,
            risk_score=risk_score,
            opportunity_score=opportunity_score.quantize(Decimal("0.0001")),
            zoning_flags={
                "needs_review": asset_type in {AssetType.LAND, AssetType.MIXED_USE},
                "zoning_friction_score": float(rule.zoning_friction_score) if rule else None,
            },
            opportunity_factors={
                "rent_growth": float(projected_appreciation),
                "supply_tension": float(neighborhood.supply_constraint_score) if neighborhood else round(rng.uniform(0.2, 0.9), 3),
                "demand_depth": float(neighborhood.demand_score) if neighborhood else round(rng.uniform(0.3, 0.95), 3),
                "transaction_tax_rate": float(rule.transaction_tax_rate) if rule else None,
            },
            availability_window={
                "listing_age_days": rng.randint(3, 60),
                "expected_close_days": rng.randint(rule.closing_days_min, rule.closing_days_max) if rule else rng.randint(20, 110),
            },
            is_active=True,
        )
        session.add(opportunity)


def _random_capital(rng: random.Random, city_code: str) -> Decimal:
    if city_code == "new-york":
        return Decimal(str(rng.randint(2_000_000, 40_000_000)))
    if city_code == "london":
        return Decimal(str(rng.randint(1_500_000, 28_000_000)))
    return Decimal(str(rng.randint(8_000_000, 120_000_000)))


def _slugify(value: str) -> str:
    return value.lower().replace(" ", "-").replace("/", "-")


def _decimal(value: object) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.0001"))


def _random_decimal_between(rng: random.Random, low: Decimal, high: Decimal) -> Decimal:
    low_float = float(low)
    high_float = float(high)
    return Decimal(f"{rng.uniform(low_float, high_float):.4f}")
