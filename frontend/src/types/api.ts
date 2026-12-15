// Types pertaining to API responses
import { taxonomicRankValues, type components } from './schema';

export type TaxonSearchSuggestion = NonNullable<
    components['schemas']['TaxonSuggestion']
>;

// Alias NSRank type from backend
export type NSRank = NonNullable<
    components['schemas']['SingleTaxonObsRequestParams']['ns_ranks']
>[number];

export type NSLevel = 's' | 'g' | 'n';

export type NSMetrics = NonNullable<components['schemas']['NSMetrics']>;

export type TaxonInfo = NonNullable<components['schemas']['TaxonInfo']>;

export type TaxonomicRank = NonNullable<components['schemas']['TaxonomicRank']>;
export const TAXON_RANK_ORDER = taxonomicRankValues;

export type BackboneNode = NonNullable<components['schemas']['BackboneNode']>;

export type RegionInfo = NonNullable<components['schemas']['RegionInfo']>;

export type RawDateRange = {
    min_date: string;
    max_date: string;
};

export type DateRange = {
    minDate: string;
    maxDate: string;
};

export type RawEstimateMetrics = {
    row_count: number;
    size_estimate: number;
};

export type EstimateMetrics = {
    rowCount: number;
    sizeEstimate: number;
};

// GeoSearch raw suggestion types and their corresponding parsed types for GeoSearch component

export type RawCountySuggestion = components['schemas']['CountySuggestion'];

export type CountySuggestion = RawCountySuggestion & RegionInfo;

export type RawParkSuggestion = components['schemas']['ParkSuggestion'];

export type ParkSuggestion = RawParkSuggestion & RegionInfo;

// Datasets/Datasources
export type DatasetInfo = NonNullable<components['schemas']['DatasetInfo']>;
// Just for documentation purposes. Also dataset -> datasource for the frontend. DWC uses Dataset, but that's confusing.
export type DatasourceKey = DatasetInfo['datasetKey']; // string (UUID)
export type DatasourceTitle = DatasetInfo['datasetTitle']; // string
export type DatasourceMap = Record<DatasourceKey, DatasourceTitle>;

export type DatasourceCount = NonNullable<
    components['schemas']['DatasetCount']
>;

export type ObservationDate = NonNullable<
    components['schemas']['ObservationDate']
>;

export type MonthlyCount = NonNullable<components['schemas']['MonthlyCount']>;

export type RangeExtentGeom =
    | components['schemas']['Polygon']
    | components['schemas']['MultiPolygon']
    | null;

export type DatasetVersion = components['schemas']['DatasetVersionInfo'];
