from app.schemas.api import CityCatalogEntry

CITY_REGISTRY: dict[str, CityCatalogEntry] = {
    "new-york": CityCatalogEntry(
        id="new-york",
        name="New York",
        currency="USD",
        country="United States",
        timezone="America/New_York",
    ),
    "london": CityCatalogEntry(
        id="london",
        name="London",
        currency="GBP",
        country="United Kingdom",
        timezone="Europe/London",
    ),
    "tel-aviv": CityCatalogEntry(
        id="tel-aviv",
        name="Tel Aviv",
        currency="ILS",
        country="Israel",
        timezone="Asia/Jerusalem",
    ),
}
