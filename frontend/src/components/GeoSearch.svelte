<!-- Middle component for extracting geographic search logic (for multiple API routes) -->
<script lang="ts" generics="T">
    import type { Snippet } from 'svelte';
    import SearchSuggestBar from '../common/SearchSuggestBar.svelte';

    type GeoSearchProps = {
        placeholder?: string | null;
        search: (term: string, signal: AbortSignal) => Promise<T[]>;
        suggestionRow: Snippet<[T, number]>;
        handleSelect: (suggestion: T) => void;
    };
    const {
        placeholder = 'Search for a region...',
        search,
        suggestionRow,
        handleSelect,
    }: GeoSearchProps = $props();

    let isLoading: boolean = $state(false);
    let suggestions: T[] = $state([]);
    let abortController = new AbortController();

    // Submit current search and return 10 results (max)
    async function handleSearchSuggest(term: string) {
        abortController?.abort();
        abortController = new AbortController();
        const { signal } = abortController;

        isLoading = true;
        try {
            const results = await search(term, signal);
            if (!signal.aborted) suggestions = results;
        } catch (e) {
            if (!signal.aborted) console.error(e);
        } finally {
            if (!signal.aborted) isLoading = false;
        }
    }
</script>

<div class="geo-searchbar">
    <SearchSuggestBar
        {placeholder}
        {handleSearchSuggest}
        {handleSelect}
        {suggestions}
        row={suggestionRow}
        {isLoading}
    />
</div>

<style>
    .geo-searchbar {
        height: 2.5rem;
        width: 100%;
    }
</style>
