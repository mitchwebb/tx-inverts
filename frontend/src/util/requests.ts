import type { FiltersState } from '../contexts/filtersContext';

// api/filters.ts
export function serializeFilters(filters: Partial<FiltersState>) {
    return {
        include_inat: filters?.includeINat ?? true,
        date_start: filters.dateStart?.toISOString(),
        date_end: filters.dateEnd?.toISOString(),
        coord_uncertainty: filters.coordUncertainty,
        datasets: filters.datasets ? [...filters.datasets] : undefined,
        regions: filters?.regions?.ids,
        ns_ranks: filters.nSRanks,
    };
}
