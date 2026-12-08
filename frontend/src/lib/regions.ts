import type { FiltersState } from '../contexts/filtersContext';
import type { RegionInfo } from '../types/api';
import { api } from './client';

export async function getRegionInfo(
    regionID: FiltersState['regions']['ids'][0]
): Promise<RegionInfo | null> {
    try {
        const { data, error } = await api.GET('/region/get_region_info', {
            params: { query: { region_id: regionID } },
        });
        if (error) throw new Error(JSON.stringify(error.detail));
        return data;
    } catch (error) {
        console.error(error);
        return null;
    }
}
