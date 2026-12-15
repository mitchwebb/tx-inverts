from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, alias_generators
from typing import Literal, List

# Literal type for possible NSRanks
NSRank = Literal['x', 'h', '1', '2', '3', '4', '5', 'u']


# Taxon Groups
class SingleTaxonID(BaseModel):
    taxon_id: str | None


class MultiTaxonIDs(BaseModel):
    taxon_ids: List[str] | None


class TaxonFilters(BaseModel):
    taxon_rank: str | None = None
    ns_ranks: List[NSRank] | None = None


# Params used to filter observation data
class ObsCoreFilters(BaseModel):
    include_inat: bool | None = True
    date_start: str | None = None
    date_end: str | None = None
    regions: List[str] | None = None
    coord_uncertainty: int | None = None


class ObsDatasetFilter(BaseModel):
    datasets: List[str] | None = None


# Class for observations requests for multiple taxa
class TaxaRequestParams(MultiTaxonIDs, TaxonFilters):
    pass


class TaxonRequestParams(SingleTaxonID, TaxonFilters):
    pass


class ObsRequestParams(ObsCoreFilters, ObsDatasetFilter):
    pass


# Class for observations request for multiple taxa
class MultiTaxaObsRequestParams(TaxaRequestParams, ObsRequestParams):
    pass


# Class for observations request for a single taxon
class SingleTaxonObsRequestParams(TaxonRequestParams, ObsRequestParams):
    pass


# Params used to make download request queries
class DownloadRequestParams(MultiTaxaObsRequestParams):
    get_estimate: bool = False  # If true, trigger query size estimate


class TextData(BaseModel):
    text: str


class ErrorResponse(BaseModel):
    detail: str


# Regions
class RegionInfo(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
    )
    id: str | UUID
    region_type: str
    name: str


# Datasets/Datasources
class DatasetInfo(BaseModel):
    """Dataset key and title pair"""
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
    )

    dataset_key: UUID
    dataset_title: str


class DatasetCount(BaseModel):
    """Occurrence counts for a given dataset"""
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True
    )
    dataset_key: str
    count: int


class ObservationDate(BaseModel):
    """Get min/max dates represented in filtered observation data for single taxon."""
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True
    )
    min_date: datetime | None
    max_date: datetime | None


class MonthlyCount(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True
    )
    event_date: datetime   # first day of the month
    count: int


# Simple GeoJSON types that avoid the issues between geojson_pydantic types and openapi-typescript
class Polygon(BaseModel):
    type: Literal['Polygon']
    coordinates: list[list[list[float]]]


class MultiPolygon(BaseModel):
    type: Literal['MultiPolygon']
    coordinates: list[list[list[list[float]]]]


class DatasetVersionInfo(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True
    )
    dataset_name: str
    last_updated_at: datetime
    doi: str
