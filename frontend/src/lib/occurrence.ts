import { datasourceTitles } from '../contexts/DatasourceTitles';
import type {
    ActiveTaxon,
    initialActiveTaxaState,
} from '../contexts/activeTaxaContext';
import type { FiltersState } from '../contexts/filtersContext';
import type {
    DatasetInfo,
    DatasourceCount,
    DatasourceMap,
    MonthlyCount,
    ObservationDate,
    RawDateRange,
} from '../types/api';
import { serializeFilters } from '../util/requests';
import { api } from './client';
import { registerRequest, resolveRequest } from './requestRegistry';

// Get observation counts for each dataset for current taxon
export async function getDatasetCounts(
    taxonID: ActiveTaxon['taxonID'],
    filters: FiltersState
): Promise<DatasourceCount[]> {
    const controller = registerRequest(taxonID, 'datasetCounts');
    try {
        const { data, error } = await api.POST(
            '/occurrence/get_dataset_counts',
            {
                signal: controller.signal,
                body: {
                    taxon_id: taxonID,
                    ...serializeFilters(filters),
                },
            }
        );
        if (error) throw new Error(JSON.stringify(error.detail));
        return data;
    } catch (error) {
        console.error(error);
        return [];
    } finally {
        resolveRequest(taxonID, 'datasetCounts', controller);
    }
}

// Logic for loading data datasets structure into browser
export async function loadDatasourceTitles() {
    try {
        const { data, error } = await api.GET(
            '/occurrence/get_datasources',
            {}
        );
        if (error) throw new Error(JSON.stringify(error.detail));
        if (data) {
            const map: DatasourceMap = Object.fromEntries(
                data.map((d: DatasetInfo) => [d.datasetKey, d.datasetTitle])
            );
            datasourceTitles.set(map);
        }
        return;
    } catch (error) {
        console.error(error);
        return null;
    }
}

// Fetches observation date ranges based on current taxon and inat inclusion
export async function getObservationDates(
    taxonID: ActiveTaxon['taxonID'],
    filters: FiltersState
): Promise<ObservationDate | null> {
    const { data, error } = await api.POST(
        '/occurrence/get_observation_dates',
        {
            body: {
                taxon_id: taxonID,
                ...serializeFilters(filters),
            },
        }
    );
    if (error) throw new Error(JSON.stringify(error.detail));
    return data ?? null;
}

export async function getDateCounts(
    taxonID: ActiveTaxon['taxonID'],
    filters: FiltersState
): Promise<MonthlyCount[]> {
    const { data, error } = await api.POST('/occurrence/get_date_counts', {
        body: {
            taxon_id: taxonID,
            ...serializeFilters(filters),
        },
    });
    if (error) throw new Error(JSON.stringify(error.detail));
    return data;
}

// Calculate occurrence totals for each dataset for currently active taxa
export function getDatasetCountTotals(
    taxaContext: typeof initialActiveTaxaState
): Record<string, number> {
    const totals = Object.values(taxaContext.taxa.items).reduce(
        (acc, taxon) => {
            if (!taxon.datasetCounts) return acc;
            for (const countInfo of taxon.datasetCounts) {
                acc[countInfo.datasetKey] =
                    (acc[countInfo.datasetKey] ?? 0) + countInfo.count;
            }
            return acc;
        },
        {} as Record<string, number>
    );
    return totals;
}
