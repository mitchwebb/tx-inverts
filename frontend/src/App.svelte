<script lang="ts">
    import Layout from './routes/Layout.svelte';
    import './app.css';
    import { taxaTree } from './contexts/TaxaTree';
    import { datasourceTitles } from './contexts/DatasourceTitles';
    import {datasetVersions} from './contexts/DatasetVersions';
    import { onMount } from 'svelte';
    import Tooltip from './common/Tooltip.svelte';
    import {
        initialTooltipState,
        setTooltipContext,
    } from './contexts/tooltipContext';
    import { loadBackbone } from './lib/taxa';
    import { loadDatasourceTitles } from './lib/occurrence';
    import { loadDatasetVersions } from './lib/meta';

    // Load taxaTree and datasets structures on mount
    onMount(() => {
        if (!$taxaTree) {
            loadBackbone();
        }
        if (!$datasourceTitles) {
            loadDatasourceTitles();
        }
        if (!$datasetVersions) {
            loadDatasetVersions();
        }
    });

    const tooltipState = $state(initialTooltipState);
    setTooltipContext(tooltipState);
</script>

<div id="theme-wrapper" data-theme={'dark'}>
    <Tooltip />
    <div id="portal-root"></div>
    <Layout />
    <div style:display="none">For Marimba</div>
</div>

<style>
    #theme-wrapper {
        height: 100%;
        width: 100%;
        display: flex;
        flex-direction: column;
    }
</style>
