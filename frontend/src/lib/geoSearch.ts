import type {
    CountySuggestion,
    ParkSuggestion,
    RawCountySuggestion,
    RawParkSuggestion,
} from '../types/api';
import { api } from './client';

/**
 * Helper to map raw county suggestion results into useable CountySuggestion objects
 * To be used in GeoSearch component
 * @param {RawCountySuggestion} json - Raw county json containing "id" and "county" keys
 */
export function parseCounties(json: RawCountySuggestion[]): CountySuggestion[] {
    return json.map((suggestion) => {
        return {
            id: suggestion.id,
            name: suggestion.name,
            regionType: 'county',
        };
    });
}

/**
 * Helper to map raw parks suggestion results into useable ParkSuggestion objects
 * To be used in GeoSearch component
 * @param {RawParkSuggestion} json - Raw park json containing "id" "prop_name", "alt_prop_name", "prop_class", and "owner" keys
 */
export function parseParks(json: RawParkSuggestion[]): ParkSuggestion[] {
    return json.map((result: RawParkSuggestion) => {
        return {
            id: result.id,
            name: result.propName,
            propName: result.propName,
            altPropName: result.altPropName,
            propClass: result.propClass,
            owner: result.owner,
            regionType: 'park',
        };
    });
}

export async function searchCounties(
    term: string,
    signal: AbortSignal
): Promise<CountySuggestion[]> {
    const { data, error } = await api.GET('/region/search_counties', {
        params: { query: { search_term: term } },
        signal,
    });
    if (error) throw error;
    return parseCounties(data);
}

export async function searchParks(
    term: string,
    signal: AbortSignal
): Promise<ParkSuggestion[]> {
    const { data, error } = await api.GET('/region/search_parks', {
        params: { query: { search_term: term } },
        signal,
    });
    if (error) throw error;
    return parseParks(data);
}
