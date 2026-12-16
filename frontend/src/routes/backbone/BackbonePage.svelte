<script lang="ts">
    import { taxaTree } from '../../contexts/TaxaTree';
    import {
        getActiveTaxaContext,
        initialTaxonState,
    } from '../../contexts/activeTaxaContext';
    import NSCircle from '../../common/NSCircle.svelte';
    import ChevronDown from '../../assets/ChevronDown.svelte';
    import ChevronRight from '../../assets/ChevronRight.svelte';
    import { tick, untrack } from 'svelte';
    import MagnifyIcon from '../../assets/MagnifyIcon.svelte';
    import { capitalizeWords } from '../../util/textHelpers';
    import LoadingIcon from '../../assets/LoadingIcon.svelte';
    import InvasiveIcon from '../../common/InvasiveIcon.svelte';
    import {
        getVisibleNodes,
        type ParsedBackboneNode,
    } from '../../util/taxonNodes';
    import { getFiltersContext } from '../../contexts/filtersContext';
    import DefaultPage from '../../common/DefaultPage.svelte';
    import InfoButton from '../../common/InfoButton.svelte';
    import NameAndAuthorship from '../../common/NameAndAuthorship.svelte';
    import { getTooltipContext } from '../../contexts/tooltipContext';
    import CheckboxInput, {
        type CheckboxPayload,
    } from '../../common/CheckboxInput.svelte';
    import { toggleArrayValue } from '../../util/toggleArrayValue';
    import { sortRankOrder } from '../../util/backbone_util';
    import {
        TAXON_RANK_ORDER,
        type BackboneNode,
        type TaxonomicRank,
    } from '../../types/api';
    import { defaultOpenTaxa } from '../../constants/backboneConstants';
    import { datasetVersions } from '../../contexts/DatasetVersions';
    import { getRouterContext } from '../../contexts/routerContext';

    const taxaContext = getActiveTaxaContext();
    const filtersContext = getFiltersContext();
    const tooltipContext = getTooltipContext();
    const routerContext = getRouterContext();

    // List of ranks shown in tree (adjustable)
    let allowedRanks: TaxonomicRank[] = $state([
        'kingdom',
        'phylum',
        'class',
        'order',
        'family',
        'tribe',
        'subtribe',
        'genus',
        'subgenus',
        'species',
        'subspecies',
    ]);

    // Derived rank order SORTED for ordered use
    let sortedRanks = $derived(sortRankOrder([...allowedRanks]));

    // Derive gridCols CSS from length of allowedRanks array
    let gridCols = $derived(
        `repeat(${allowedRanks.length}, minmax(max-content, 1fr))`
    );

    // Start openNodes using defaultOpenIDs (a list of taxonIDs)
    let openNodes: Set<string> = $derived(new Set(defaultOpenTaxa));

    // Minimum pixel movement to count as dragging
    const minMoveThreshold = 5;
    let isDragging: boolean = $state.raw(false);

    let initialTaxonOpened: boolean = $state(false);

    let visibleNodes: ParsedBackboneNode[] = $state.raw([]);

    function handleHeaderClick(e: MouseEvent | KeyboardEvent) {
        if (!e.currentTarget) return;
        const target = e.currentTarget as HTMLElement;
        tooltipContext.content = headerMenu;
        tooltipContext.visible = true;
        tooltipContext.target = target;
        tooltipContext.backgroundColor =
            getComputedStyle(target).backgroundColor;
    }

    function handleRankToggle(payload: CheckboxPayload) {
        const newArray: TaxonomicRank[] = toggleArrayValue(
            allowedRanks,
            payload.value as TaxonomicRank,
            payload.checked
        );
        allowedRanks = newArray;
    }

    function handleNodeClick(e: MouseEvent | KeyboardEvent) {
        // Ignore clicks while dragging
        if (isDragging) {
            isDragging = false;
            return;
        }

        const target = e.currentTarget as HTMLElement;
        if (!target || !target.id) return;

        const taxonID = target.id;
        const set = new Set(openNodes);
        const isOpen = set.has(taxonID);

        // Toggle node open state
        if (isOpen) {
            set.delete(taxonID);
        } else {
            set.add(taxonID);
        }
        // Reassign openNodes
        openNodes = set;

        const targetTaxonID = target.id;
        moveToTaxon(targetTaxonID);
    }

    function setActiveTaxon(e: MouseEvent) {
        e.stopPropagation();

        // Ignore clicks while dragging
        if (isDragging) {
            isDragging = false;
            return;
        }

        const target = e.currentTarget as HTMLElement;
        const parentNode = target.parentNode as HTMLElement;

        if (!target || !parentNode || !parentNode.id) return;

        const targetID = parentNode.id;

        // If taxon is already selected, deselect it
        if (taxaContext.taxa.ids.includes(targetID)) {
            taxaContext.taxa.remove(targetID);
            // Otherwise, select it
        } else {
            taxaContext.taxa.add({
                ...initialTaxonState,
                taxonID: targetID,
            });
        }
    }

    function openTaxon(taxonID: BackboneNode['taxonID']) {
        if (openNodes.has(taxonID)) return; // already open, do nothing

        const set = new Set(openNodes);
        let currentID = taxonID;

        while (currentID) {
            set.add(currentID);
            const currentNode = $taxaTree?.get(currentID);
            if (!currentNode || !currentNode.parentNameUsageID) break;
            // If the asked-for node represents a rank that is hidden, show this rank
            const taxonRank = currentNode.taxonRank;
            if (taxonRank && !allowedRanks.includes(taxonRank)) {
                allowedRanks = [...allowedRanks, taxonRank];
            }
            currentID = currentNode.parentNameUsageID;
        }
        openNodes = set;

        moveToTaxon(taxonID);
    }

    // Function to slide taxonomic tree window to selected taxon
    async function moveToTaxon(targetID: BackboneNode['taxonID'] | string) {
        await tick();

        const idString = targetID.toString();
        // Assuming taxonID is a string or number matching the div id
        const el = document.getElementById(idString);
        if (el) {
            const nodeRect = el.getBoundingClientRect();
            // Find position of node in scrollable container
            const container = document.getElementById('backbone-page-body');
            const containerRect = container?.getBoundingClientRect();

            if (!containerRect || !container) return;

            const nodeWidth = nodeRect.width;

            // Get click offset relative to container and convert to scroll offset
            const offsetTop = nodeRect.top - containerRect.top;
            const scrollOffsetTop = offsetTop + container.scrollTop;

            const offsetLeft =
                nodeRect.left + nodeWidth / 2 - containerRect.left;
            const scrollOffsetLeft = offsetLeft + container.scrollLeft;

            // Scroll so the element is centered in container
            container.scrollTo({
                top: scrollOffsetTop - containerRect.height / 2,
                left: scrollOffsetLeft - containerRect.width / 2,
                behavior: 'smooth',
            });
        }
    }

    function handleWindowDrag(e: PointerEvent) {
        const container = document.getElementById('backbone-page-body');

        if (!e.currentTarget || !container || e.pointerType === 'touch') return;

        isDragging = false;

        const origin = {
            x: e.clientX,
            y: e.clientY,
        };

        const originalScroll = {
            top: container?.scrollTop,
            left: container?.scrollLeft,
        };

        function dragToScroll(e: PointerEvent) {
            const coordChange = {
                x: e.clientX - origin.x,
                y: e.clientY - origin.y,
            };

            if (
                !isDragging &&
                (Math.abs(coordChange.x) > minMoveThreshold ||
                    Math.abs(coordChange.y) > minMoveThreshold)
            ) {
                isDragging = true;
            }

            container?.scrollTo({
                top: originalScroll.top - coordChange.y,
                left: originalScroll.left - coordChange.x,
            });
        }

        function endWindowDrag() {
            window.removeEventListener('pointermove', dragToScroll);
            window.removeEventListener('pointerup', endWindowDrag);
            // Reset after click handlers have fired
            setTimeout(() => {
                isDragging = false;
            }, 0);
        }

        window.addEventListener('pointerup', endWindowDrag);
        window.addEventListener('pointermove', dragToScroll);
    }

    // Determine if passed taxonID is a parent node in the taxaTree
    function taxonIsParent(id: string): boolean {
        if (!$taxaTree) return false;
        for (const node of $taxaTree.values()) {
            if (node.parentNameUsageID === id) return true;
        }
        return false;
    }

    // Parse visible nodes tree every render based on dependencies
    $effect(() => {
        if ($taxaTree) {
            visibleNodes = getVisibleNodes(
                $taxaTree,
                openNodes,
                new Set(allowedRanks)
            );
        }
    });

    // Track which active IDs have already been auto-opened
    // This facilitates not auto-opening active taxa on repeat
    let handledIDs = new Set<string>();

    // Iterate through taxonIDs in context, attempt to open each
    // openTaxon will ignore those that are already open
    $effect(() => {
        const ids = taxaContext.taxa.ids;
        const tree = $taxaTree;

        if (!tree) return;

        // React to taxaContext, NOT handledIDs changes
        untrack(() => {
            for (const id of ids) {
                // Skip taxa that have already been handled
                if (handledIDs.has(id)) continue;
                handledIDs.add(id);
                openTaxon(id);
            }
            // Forget removed IDs so that re-activating reopens them
            for (const id of handledIDs) {
                if (!ids.includes(id)) handledIDs.delete(id);
            }
        });
    });

    // Check for latest active taxon node and scroll to it
    $effect(() => {
        const lastAddedTaxonID = taxaContext.taxa.ids.slice(-1)[0];
        if (
            lastAddedTaxonID &&
            !initialTaxonOpened &&
            visibleNodes.length > 0
        ) {
            const activeNodeExists = visibleNodes.some(
                (node) => node.taxonID === lastAddedTaxonID
            );

            if (activeNodeExists) {
                moveToTaxon(lastAddedTaxonID);
                initialTaxonOpened = true; // Prevents this from running again.
            }
        }
    });
</script>

{#snippet headerMenu()}
    <div>
        {#each TAXON_RANK_ORDER as rank}
            <CheckboxInput
                name={rank}
                value={rank}
                handler={handleRankToggle}
                checked={allowedRanks.includes(rank)}
            >
                {rank}
            </CheckboxInput>
        {/each}
    </div>
{/snippet}

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<DefaultPage>
    <div
        id="backbone-page-body"
        role="application"
        class={[{ loading: !$taxaTree }]}
        tabindex="0"
        aria-label="Backbone navigation viewport"
        style:grid-template-columns={gridCols}
        onpointerdown={handleWindowDrag}
        onkeydown={null}
    >
        {#each sortedRanks as rank, i}
            <!-- Flag last header for styling -->
            {@const last = i == sortedRanks.length - 1}
            <div
                class="taxon-rank-header grid-item"
                class:last
                style:grid-column={i + 1}
                onclick={handleHeaderClick}
                onkeydown={handleHeaderClick}
                role="columnheader"
                tabindex={i}
            >
                {capitalizeWords(rank)}
            </div>
        {/each}
        {#if !$taxaTree}
            <div id="taxa-loading-icon" class="icon">
                <LoadingIcon />
            </div>
        {/if}
        {#if $taxaTree}
            {#each visibleNodes as node, i}
                <!-- Find parent node index -->
                {@const parentIndex = visibleNodes.findIndex(
                    (n) => n.taxonID === node.effectiveParentID
                )}
                <!-- Make sure parent node was found, then get rank index -->
                {@const parentRank =
                    parentIndex >= 0
                        ? visibleNodes[parentIndex]?.taxonRank
                        : null}
                {@const parentCol = parentRank
                    ? sortedRanks.indexOf(parentRank) + 1
                    : null}
                <!-- Get current column -->
                {@const nodeCol =
                    node.taxonRank !== null
                        ? sortedRanks.indexOf(node.taxonRank) + 1
                        : 0}
                <!-- Find offset between current and parent -->
                {@const offset = parentCol !== null ? nodeCol - parentCol : 0}
                <!-- Determine if we need a horizontal line -->
                {@const showHorizontalLine = offset > 0}
                <!-- Check if node has children -->
                {@const hasChildren = taxonIsParent(node.taxonID)}
                {@const nSRank =
                    filtersContext.includeINat !== false
                        ? node.nSRankState
                        : node.nSRankStateNoINat}
                {@const nextColor = taxaContext.getNextColor()}

                <div
                    role="button"
                    tabindex="0"
                    id={node.taxonID}
                    class="taxon-node-wrapper"
                    style:grid-column={nodeCol}
                    style:grid-row={i + 2}
                    onclick={handleNodeClick}
                    onkeypress={handleNodeClick}
                >
                    <button
                        class={[
                            'taxon-node-label',
                            `${hasChildren ? 'branch' : 'leaf'}`,
                        ]}
                        class:invasive-taxon={node.uSInvasive}
                        class:dubious-taxon={node.taxonomicStatus !==
                            'accepted'}
                    >
                        {#if node.uSInvasive}
                            <div class="invasive-icon taxon-icon icon">
                                <InvasiveIcon />
                            </div>
                        {:else if node.nSRankState && node.taxonRank == 'species'}
                            <div class="rank-circle taxon-icon icon">
                                <NSCircle
                                    active={true}
                                    rank={nSRank ?? 'u'}
                                    level="s"
                                />
                            </div>
                        {/if}
                        {#if hasChildren}
                            <div class="taxon-chevron icon">
                                {#if openNodes.has(node.taxonID)}
                                    <ChevronDown />
                                {:else}
                                    <ChevronRight />
                                {/if}
                            </div>
                        {/if}
                        <div class="name-and-authorship">
                            <NameAndAuthorship info={node} />
                        </div>
                    </button>
                    <button
                        class="taxon-select-icon icon"
                        class:active={taxaContext.taxa.ids.some(
                            (taxonID) => taxonID == node.taxonID
                        )}
                        style:color={taxaContext.taxa.get(node.taxonID)
                            ? taxaContext.taxa.get(node.taxonID)?.color
                            : nextColor}
                        onclick={setActiveTaxon}
                    >
                        <MagnifyIcon />
                    </button>
                </div>
                {#if showHorizontalLine}
                    <span
                        class="horizontal-line"
                        style:grid-column={`${parentCol} / span ${offset}`}
                        style:grid-row={i + 2}
                    >
                    </span>
                {/if}

                {@const showVerticalLine = parentIndex >= 0}

                {#if showVerticalLine}
                    {@const siblings = visibleNodes.filter(
                        (n) => n.parentNameUsageID === node.parentNameUsageID
                    )}
                    {@const isLastChild =
                        siblings.length &&
                        siblings[siblings.length - 1]?.taxonID === node.taxonID}
                    {#if isLastChild}
                        <div
                            class="vertical-line"
                            style:grid-column={parentCol}
                            style:grid-row={`${parentIndex + 3} / span ${i - parentIndex}`}
                        ></div>
                    {/if}
                {/if}
            {/each}
            <!-- Filler row to provide padding at bottom of selection area -->
            <div
                class="filler-row"
                style:grid-row={visibleNodes.length + 2}
                style:grid-column={1 / -1}
            ></div>
        {/if}
    </div>
    <div class="backbone-disclaimer">
        <InfoButton type="tooltip">
            <div>
                This taxonomic structure is derived from the Catalogue of Life
                taxonomic backbone.
            </div>
            <div>
                For more information, see our
                <a
                    href="/about/txinverts#about-backbone-section"
                    target="_blank"
                    onclick={(e) => {
                        e.preventDefault();
                        routerContext.navigate(
                            '/about/txinverts#about-backbone-section'
                        );
                    }}
                >
                    About Page
                </a>.
            </div>
            {#if $datasetVersions && $datasetVersions?.['backbone']?.['doi']}
                {@const backboneDOI = $datasetVersions?.['backbone']?.['doi']}
                <div id="backbone-doi">
                    <a href="https://doi.org/{backboneDOI}" target="_blank">
                        DOI: {backboneDOI}
                    </a>
                </div>
            {/if}
        </InfoButton>
    </div>
</DefaultPage>

<style>
    #backbone-doi {
        margin-top: 0.5rem;
        font-size: 0.8rem;
        font-weight: 400;
    }
    .backbone-disclaimer {
        position: absolute;
        right: 0.25rem;
        bottom: 0.25rem;
        opacity: 0.5;
        transition: opacity 0.25s ease-in-out;
        height: 1rem;
        color: var(--text-default);
        text-align: justify;
    }
    .backbone-disclaimer:hover {
        opacity: 1;
    }
    #taxa-loading-icon {
        margin: 0.5rem;
        color: var(--fill-color);
    }
    #backbone-page-body.loading {
        cursor: wait;
    }
    .filler-row {
        height: 1.5rem;
    }
    .taxon-select-icon {
        background: transparent;
        padding: 0rem;
        flex-shrink: 0;
        visibility: hidden;
    }
    .taxon-node-wrapper:hover > .taxon-select-icon,
    .taxon-select-icon.active {
        visibility: visible;
    }
    /* Never hide icons when on mobile device */
    @media (hover: none) {
        .taxon-select-icon {
            visibility: visible;
        }
        /* Force a default color for mobile device icon */
        .taxon-select-icon:not(.active) {
            color: var(--text-default) !important;
            opacity: 0.25;
        }
    }
    .spacer-row {
        height: 1rem;
    }
    .taxon-chevron {
        flex-shrink: 0;
        width: 1.5rem;
    }
    .taxon-node-label {
        position: relative;
        background-color: transparent;
        width: fit-content;
        /* color: var(--text-default); */
        border: none;
        padding: 0 0.5rem 0 0;
        text-align: left;
        display: flex;
        align-items: center;
        white-space: nowrap;
        padding-top: 4px;
    }
    /* Compensates for leaf nodes not having chevron icon, which provides its own spacing */
    .taxon-node-label.leaf > .name-and-authorship {
        margin: 0 0 0 0.25rem;
    }
    .taxon-node-label.active {
        font-weight: bold;
    }
    .taxon-node-wrapper {
        padding-right: 1rem;
        display: flex;
        align-items: center;
        position: relative;
    }
    .vertical-line {
        border-left: 1px solid var(--border);
    }
    .vertical-line,
    .horizontal-line {
        margin-left: calc(0.5rem + 3px);
        margin-bottom: calc(0.5rem + 3px);
    }
    .horizontal-line {
        border-bottom: 1px solid var(--border);
    }
    .taxon-rank-header {
        position: sticky;
        top: 0;
        z-index: 2;
        color: var(--text-default);
        text-align: left;
        background-color: var(--container-highlight);
        border-bottom: 1px solid var(--container-shadow);
        font-weight: 600;
        user-select: none;
        display: flex;
        height: 3rem;
        align-items: flex-end;
        padding: 0.5rem;
        box-sizing: border-box;
        cursor: pointer;
    }
    .taxon-rank-header:not(.last) {
        border-right: 1px solid var(--container-shadow);
    }
    #backbone-page-body {
        height: 100%;
        display: grid;
        background-color: var(--container-mid);
        grid-auto-rows: max-content;
        border-radius: 3px;
        justify-content: baseline;
        transition: all 0.1 ease-in-out;
        cursor: grab;
        box-sizing: border-box;
        overflow: auto;
        user-select: none;
    }

    .taxon-name > * {
        vertical-align: middle;
    }
</style>
