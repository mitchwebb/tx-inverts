from uuid import UUID
from pydantic import BaseModel, ConfigDict, alias_generators


# County information model
class CountySuggestion(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
    )
    id: UUID
    name: str


# Park information model
class ParkSuggestion(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
    )
    id: UUID
    prop_name: str
    alt_prop_name: str
    prop_class: str
    owner: str
