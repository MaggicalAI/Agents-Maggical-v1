from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class CityCatalogEntry(BaseModel):
    id: str
    name: str
    currency: str
    country: str
    timezone: str
