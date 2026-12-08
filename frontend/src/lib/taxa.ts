import { taxaTree } from '../contexts/TaxaTree';
import type { ActiveTaxon } from '../contexts/activeTaxaContext';
import type { FiltersState } from '../contexts/filtersContext';
import type { BackboneNode, NSMetrics, TaxonInfo } from '../types/api';
import { serializeFilters } from '../util/requests';
import { api } from './client';
import { registerRequest, resolveRequest } from './requestRegistry';

// Get taxon info (triggered by change in taxonContext.activeTaxonID)
export async function getTaxonInfo(
    taxonID: ActiveTaxon['taxonID']
): Promise<TaxonInfo> {
    const controller = registerRequest(taxonID, 'getTaxonInfo');

    try {
        const { data, error } = await api.GET('/taxon/get_taxon_info', {
            signal: controller.signal,
            params: { query: { taxon_id: taxonID } },
        });
        if (error) throw new Error(JSON.stringify(error.detail));
        return data;
    } finally {
        resolveRequest(taxonID, 'getTaxonInfo', controller);
    }
}

// Get nSMetrics of activeSpecies (plus observationCount since it's convenient)
export async function getNSMetrics(
    taxonID: ActiveTaxon['taxonID'],
    filters: FiltersState
): Promise<NSMetrics> {
    const controller = registerRequest(taxonID, 'getNSMetrics');

    try {
        const { data, error } = await api.POST('/ranking/get_ns_metrics', {
            signal: controller.signal,
            body: {
                taxon_id: taxonID,
                ...serializeFilters(filters),
            },
        });
        if (error) throw new Error(JSON.stringify(error.detail));
        return data;
    } finally {
        resolveRequest(taxonID, 'getNSMetrics', controller);
    }
}

// Logic for loading backbone structure into browser
export async function loadBackbone() {
    try {
        const { data, error } = await api.GET('/taxon/get_backbone', {});
        if (error) throw new Error(JSON.stringify(error.detail));

        const tree: BackboneNode[] = await data;

        if (tree) {
            const taxaMap = new Map(tree.map((node) => [node.taxonID, node]));
            taxaTree.set(taxaMap);
        }
        return;
    } catch (error) {
        console.error(error);
        return null;
    }
}

// Get list of qualified taxon_ids from backend, given various taxon/observation filters
// DOES NOT filter by parent taxa (uses Animalia explicitly)
export async function getQualifiedTaxa(
    filters: Partial<FiltersState>,
    signal?: AbortSignal
): Promise<string[] | null> {
    try {
        const { data, error } = await api.POST('/taxon/get_qualified_taxa', {
            signal,
            body: {
                taxon_ids: null,
                ...serializeFilters(filters),
            },
        });
        if (error) throw new Error(JSON.stringify(error.detail));
        return data;
    } catch (error) {
        console.error(error);
        return null;
    }
}
