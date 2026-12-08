<!-- General layout component for tx-inverts, handling various contexts and reactivity -->
<script lang="ts">
    import {
        initialMapState,
        setMapContext,
        type MapState,
    } from '../contexts/mapContext';
    import HeaderBar from '../components/Header/HeaderBar.svelte';
    import {
        EMPTY_NS_VALUES,
        getActiveTaxaContext,
        initialActiveTaxaState,
        setActiveTaxaContext,
        type ActiveTaxaState,
        type ActiveTaxon,
    } from '../contexts/activeTaxaContext';
    import Router from './Router.svelte';
    import {
        initialRouterState,
        setRouterContext,
        type RouterState,
    } from '../contexts/routerContext';
    import { getNSMetrics, getQualifiedTaxa, getTaxonInfo } from '../lib/taxa';
    import {
        initialModalState,
        setModalContext,
        type ModalState,
    } from '../contexts/modalContext';
    import Modal from './Modal.svelte';
    import {
        getDatasetCounts,
        getDateCounts,
        getObservationDates,
    } from '../lib/occurrence';
    import {
        getFiltersContext,
        initialFiltersState,
        setFiltersContext,
        type FiltersState,
    } from '../contexts/filtersContext';
    import { type RegionInfo } from '../types/api';
    import {
        initialSidebarState,
        setSidebarContext,
        type SidebarState,
    } from '../contexts/sidebarContext';
    import { untrack } from 'svelte';
    import {
        initialMetricsState,
        setMetricsContext,
        type MetricsParams,
    } from '../contexts/metricsParamsContext';
    import {
        initialRankingsState,
        setRankingsContext,
        type RankingsState,
    } from '../contexts/rankingsContext';
    import { TAXON_COLORS } from '../constants/taxa';
    import { makeIDCollection } from '../util/collection.svelte';
    import { isNarrowView } from '../contexts/device';
    import MobileSidebar from '../components/Sidebar/MobileSidebar.svelte';
    import {
        getFilterValues,
        RANK_AFFECTING_FILTER_KEYS,
        TAXA_FILTER_KEYS,
    } from '../constants/sidebarFilters';
    import { abortAllIDRequests } from '../lib/requestRegistry';
    import { countActiveFilters } from '../lib/filters.svelte';
    import { dataset } from '../contexts/DatasetVersions';

    // INITIALIZE CONTEXTS //

    // TAXA //
    // Make taxa collection (easier way of managing taxa info reactively)
    const taxaCollection = makeIDCollection<ActiveTaxon, string>(
        (t) => t.taxonID,
        // Load taxonInfo on add
        loadTaxonInfo,
        cancelTaxonLoading
    );
    const taxaState: ActiveTaxaState = $state(initialActiveTaxaState);

    // Set logic for setting next color of active taxon (if all colors are used, will use least used color)
    function getNextTaxonColor(): string {
        // Tally up colors and how often they're already represented
        const colorCounts = Object.fromEntries(
            TAXON_COLORS.map((color) => [color, 0])
        );
        taxaState.taxa.items.forEach((t) => {
            if (t.color in colorCounts) {
                colorCounts[t.color] = (colorCounts[t.color] ?? 0) + 1;
            }
        });
        // Return least-used color
        return TAXON_COLORS.reduce((acc, curr) =>
            (colorCounts[curr] ?? 0) < (colorCounts[acc] ?? 0) ? curr : acc
        );
    }

    taxaState.getNextColor = getNextTaxonColor;
    taxaState.taxa = taxaCollection;
    setActiveTaxaContext(taxaState);
    const taxaContext = getActiveTaxaContext();

    // FILTERS //
    const filtersState: FiltersState = $state(initialFiltersState);
    filtersState.regions = makeIDCollection<RegionInfo, string>((c) => c.id);
    setFiltersContext(filtersState);
    const filtersContext = getFiltersContext();

    // MAP //
    const mapState: MapState = $state(initialMapState);
    setMapContext(mapState);

    // ROUTER
    const routerState: RouterState = $state(initialRouterState);
    setRouterContext(routerState);

    // MODALS
    const modalState: ModalState = $state(initialModalState);
    setModalContext(modalState);

    // SIDEBAR
    const sidebarState: SidebarState = $state(initialSidebarState);
    setSidebarContext(sidebarState);

    // METRICS
    const metricsParamsState: MetricsParams = $state(initialMetricsState);
    setMetricsContext(metricsParamsState);

    // RANKINGS PAGE
    const rankingsState: RankingsState = $state(initialRankingsState);
    setRankingsContext(rankingsState);

    // Get list of qualified taxonIDs given various filters (for rankings page)
    let qualifiedTaxaController: AbortController;
    $effect(() => {
        // Kick off reactivity to all TAXA_FILTER_KEYS
        const _ = getFilterValues(TAXA_FILTER_KEYS, filtersState);

        qualifiedTaxaController?.abort();
        qualifiedTaxaController = new AbortController();

        if (countActiveFilters(filtersState, 'taxon') === 0) {
            rankingsState.qualifiedTaxonIDs = null;
            return;
        }

        untrack(async () => {
            try {
                rankingsState.ranksLoading = true;
                const result = await getQualifiedTaxa(
                    filtersContext,
                    qualifiedTaxaController.signal
                );

                if (qualifiedTaxaController.signal.aborted) return;

                rankingsState.qualifiedTaxonIDs = result ?? null;
            } finally {
                if (!qualifiedTaxaController.signal.aborted) {
                    rankingsState.ranksLoading = false;
                }
            }
        });
    });

    // Retrieve and set taxon info in context
    async function loadTaxonInfo(taxonID: string) {
        const taxon = taxaContext.taxa.get(taxonID);
        if (!taxon || taxon.taxonID === taxon.lastLoadedID) return;

        taxon.taxonLoading = true;
        taxon.taxonError = false;

        // Clear taxonInfo and nSValues in context
        taxon.info = null;
        taxon.nSValues = EMPTY_NS_VALUES;
        taxon.color = taxaContext.getNextColor();

        try {
            const taxonInfo = await getTaxonInfo(taxonID);
            taxon.info = taxonInfo;
            taxon.lastLoadedID = taxonID;
            taxon.taxonLoading = false;
        } catch (error) {
            if (error instanceof DOMException && error.name === 'AbortError')
                return;
            taxon.taxonError = true;
            taxon.taxonLoading = false;
        }
    }

    // Get NSValues for all taxa on filters change
    $effect(() => {
        // Kick off reactivity to all RANK_AFFECTING_FILTER_KEYS
        const _ = getFilterValues(RANK_AFFECTING_FILTER_KEYS, filtersContext);

        untrack(() => {
            for (const taxonID of taxaContext.taxa.ids) {
                const taxon = taxaContext.taxa.get(taxonID);
                if (!taxon) continue;
                loadNSValues(taxonID, filtersContext);
            }
        });
    });

    // Get NSValues for currently empty taxa on taxonIDs change
    $effect(() => {
        // Kick off reactivity to all taxonIDs
        const taxonIDs = taxaContext.taxa.ids;

        untrack(() => {
            for (const taxonID of taxonIDs) {
                const taxon = taxaContext.taxa.get(taxonID);

                // Check to make sure taxon exists and that it doesn't already have values
                // observationCount is the easiest to grab
                if (!taxon || taxon.nSValues.observationCount !== null)
                    continue;

                loadNSValues(taxonID, filtersContext);
            }
        });
    });

    /**
     * Call getNSMetrics for a specific taxonID and set of filters.
     * Sets nSValues for given taxon in context.
     *
     * @param taxonID
     * @param filters
     */
    async function loadNSValues(
        taxonID: ActiveTaxaState['taxa']['items'][0]['taxonID'],
        filters: FiltersState
    ) {
        const taxon = taxaContext.taxa.get(taxonID);
        if (!taxon) return;

        taxon.nSValuesLoading = true;

        try {
            const NSResult = await getNSMetrics(taxonID, filters);
            taxon.nSValues = NSResult;
            if (taxaContext.taxa.get(taxonID)) {
                taxon.nSValuesLoading = false;
            }
        } catch (error) {
            if (error instanceof DOMException && error.name === 'AbortError') {
                return; // Cancelled on purpose, not a failure
            }
            console.error(error);
            if (taxaContext.taxa.get(taxonID)) {
                taxon.nSValuesLoading = false;
            }
        }
    }

    // Function for clearing an abortController when removing a taxonID
    export function cancelTaxonLoading(taxonID: string) {
        abortAllIDRequests(taxonID);
    }

    /**
     * Helper function for calling and parsing information
     * from metrics functions for all active taxa, as well
     *
     * @param taxonIDs
     * @param loadingKey
     * @param request
     * @param apply
     */
    function fetchActiveTaxaMetric<T>(
        taxonIDs: string[],
        loadingKey:
            | 'datasetCountsLoading'
            | 'dateRangeLoading'
            | 'dateCountsLoading',
        request: (taxonID: string) => Promise<T>,
        apply: (taxonID: string, result: T) => void
    ) {
        for (const taxonID of taxonIDs) {
            const taxon = taxaContext.taxa.get(taxonID);
            if (taxon) taxon[loadingKey] = true;
        }

        return Promise.all(
            taxonIDs.map(async (taxonID) => {
                try {
                    const result = await request(taxonID);
                    apply(taxonID, result);
                } finally {
                    const taxon = taxaContext.taxa.get(taxonID);
                    if (taxon) taxon[loadingKey] = false;
                }
            })
        );
    }

    // Get aggregated datasetCounts for each taxon
    $effect(() => {
        // Kick off reactivity using rank_affecting_filter_keys and taxonIDs
        const filters = getFilterValues(
            RANK_AFFECTING_FILTER_KEYS,
            filtersContext,
            ['datasets']
        );

        const _ = taxaContext.taxa.ids;

        untrack(() =>
            fetchActiveTaxaMetric(
                taxaContext.taxa.ids,
                'datasetCountsLoading',
                (taxonID) => getDatasetCounts(taxonID, filtersContext),
                (taxonID, counts) => {
                    const taxon = taxaContext.taxa.get(taxonID);
                    if (taxon) taxon.datasetCounts = counts;
                }
            )
        );
    });

    // Get min/max observationDates for each taxon
    $effect(() => {
        // Kick off reactivity using rank_affecting_filter_keys and taxonIDs
        const filters = getFilterValues(
            RANK_AFFECTING_FILTER_KEYS,
            filtersContext,
            ['dateStart', 'dateEnd']
        );

        const _ = taxaContext.taxa.ids;

        untrack(() =>
            fetchActiveTaxaMetric(
                taxaContext.taxa.ids,
                'dateRangeLoading',
                (taxonID) => getObservationDates(taxonID, filtersContext),
                (taxonID, range) => {
                    const taxon = taxaContext.taxa.get(taxonID);
                    if (!taxon || !range) return;

                    taxon.dateMin = range.minDate
                        ? new Date(range.minDate)
                        : null;
                    taxon.dateMax = range.maxDate
                        ? new Date(range.maxDate)
                        : null;
                }
            )
        );
    });

    // Get aggregated monthly counts for each taxon
    $effect(() => {
        // Kick off reactivity using rank_affecting_filter_keys and taxonIDs
        const filters = getFilterValues(
            RANK_AFFECTING_FILTER_KEYS,
            filtersContext,
            ['dateStart', 'dateEnd']
        );
        const _ = taxaContext.taxa.ids;

        untrack(() =>
            fetchActiveTaxaMetric(
                taxaContext.taxa.ids,
                'dateCountsLoading',
                (taxonID) => getDateCounts(taxonID, filtersContext),
                (taxonID, counts) => {
                    const taxon = taxaContext.taxa.get(taxonID);
                    if (taxon)
                        taxon.dateCounts = counts.map(
                            ({ eventDate, count }) => ({
                                [eventDate]: count,
                            })
                        );
                }
            )
        );
    });
</script>

<div id="layout" class:mobile={$isNarrowView}>
    <Modal />
    <HeaderBar />
    <div id="page-body">
        <Router />
        <!-- Render mobile sidebar here so that it sits on top (if narrow view and needed on current page) -->
        {#if $isNarrowView && !['/about/txinverts', '/about/walkthrough'].includes(routerState.url.pathname)}
            <MobileSidebar />
            <div id="mobile-sidebar-buffer"></div>
        {/if}
    </div>
</div>

<style>
    #mobile-sidebar-buffer {
        height: 55px;
        width: 100%;
        flex-shrink: 0;
        padding: 0.5rem;
        box-sizing: border-box;
    }
    #layout.mobile {
        overflow: hidden;
        height: 100dvh;
    }
    #layout {
        height: 100%;
        display: flex;
        flex-direction: column;
        position: relative;
        width: 100%;
        min-width: 320px;
        background-color: var(--container-shadow);
    }
    #page-body {
        height: 100%;
        overflow: auto;
        box-sizing: border-box;
        flex-grow: 0;
        flex-shrink: 1;
        min-height: 0;
        display: flex;
        flex-direction: column;
    }
</style>
