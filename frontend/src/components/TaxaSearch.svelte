<script lang="ts">
    import InvasiveIcon from '../common/InvasiveIcon.svelte';
    import NameAndAuthorship from '../common/NameAndAuthorship.svelte';
    import SearchSuggestBar from '../common/SearchSuggestBar.svelte';
    import {
        getActiveTaxaContext,
        initialTaxonState,
    } from '../contexts/activeTaxaContext';
    import { api } from '../lib/client';
    import type { TaxonSearchSuggestion } from '../types/api';
    import { capitalizeWords } from '../util/textHelpers';

    type TaxaSearchProps = {
        placeholder?: string | null;
        handleBlur?: () => void;
        autoFocus?: boolean;
        replace?: boolean;
        excludeSpecies?: boolean;
        onSelect?: () => void;
    };

    const {
        placeholder = 'Search for inverts...',
        handleBlur,
        autoFocus = false,
        replace = false,
        excludeSpecies = false,
        onSelect,
    }: TaxaSearchProps = $props();

    const taxaContext = getActiveTaxaContext();

    let isLoading: boolean = $state(false);
    let suggestions: TaxonSearchSuggestion[] = $state([]);

    let abortController = new AbortController();

    // Submit current search and return 10 results (max)
    async function handleSearchSuggest(inputText: string) {
        suggestions = [];
        // Abort the previous request if there is one
        if (abortController) abortController.abort();
        // Create new AbortController
        const controller = new AbortController();
        abortController = controller;
        try {
            // Set is loading
            isLoading = true;
            // Send search request
            const { data, error } = await api.GET(
                '/taxon/taxon_search_suggest',
                {
                    signal: controller.signal,
                    params: {
                        query: {
                            search_term: inputText,
                            exclude_species: excludeSpecies,
                        },
                    },
                }
            );
            // Error
            if (error) throw new Error(JSON.stringify(error.detail));
            // Ending loading
            suggestions = data;
        } catch (error) {
            // Superseded by a newer request, not a failure
            if (controller.signal.aborted) return;
            console.error(error);
        } finally {
            // Only the latest request may end loading
            if (abortController === controller) isLoading = false;
        }
    }

    function handleTaxonSelect(suggestion: TaxonSearchSuggestion) {
        if (!suggestion.taxonID) return;

        if (replace) taxaContext.taxa.clear();

        taxaContext.taxa.add({
            ...initialTaxonState,
            taxonID: suggestion.taxonID,
        });

        if (onSelect) {
            onSelect();
        }
    }
</script>

{#snippet row(suggestion: TaxonSearchSuggestion)}
    <div
        class="taxon-suggestion-wrapper"
        class:invasive-taxon={suggestion.uSInvasive}
    >
        <div class="scientific-name-wrapper">
            <div class="taxon-suggestion-name">
                <NameAndAuthorship info={suggestion} />
                {#if !!suggestion.vernacularNames}
                    <span class="suggestion-vernacular-name thin">
                        {capitalizeWords(suggestion.vernacularNames)}
                    </span>
                {/if}
            </div>
            {#if suggestion.uSInvasive}
                <div class="invasive-icon icon">
                    <InvasiveIcon />
                </div>
            {/if}
        </div>
        <div class="taxon-rank">
            {suggestion.taxonRank}
        </div>
    </div>
{/snippet}

<SearchSuggestBar
    {placeholder}
    {autoFocus}
    {handleBlur}
    {handleSearchSuggest}
    handleSelect={handleTaxonSelect}
    {suggestions}
    {row}
    {isLoading}
/>

<style>
    .taxon-suggestion-name {
        display: flex;
        flex-direction: column;
        align-items: left;
        justify-content: left;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .suggestion-vernacular-name {
        font-size: 0.8rem;
    }
    .taxon-suggestion-wrapper {
        display: flex;
        justify-content: space-between;
        align-items: center;
        width: 100%;
        gap: 0.25rem;
    }
    .invasive-icon {
        display: inline-block;
        margin-left: 0.5rem;
        height: 1.5rem;
        width: 1.5rem;
    }
    .scientific-name-wrapper {
        display: flex;
        align-items: center;
        white-space: nowrap;
        flex-shrink: 1;
        overflow: hidden;
        text-overflow: ellipsis;
        gap: 0.25rem;
    }
    .taxon-rank {
        opacity: 0.5;
        font-size: 0.75rem;
    }
</style>
