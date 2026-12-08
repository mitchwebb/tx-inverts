from pydantic import BaseModel, ConfigDict, Field, alias_generators


class NSMetrics(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
    )
    range_extent_km2: float | None
    observation_count: int | None
    number_of_occurrences: int | None = Field(
        description="Null when compute_occurrences is False"
    )
    area_of_occupancy_4km2_bins: int | None
    area_of_occupancy_1km2_bins: int | None
