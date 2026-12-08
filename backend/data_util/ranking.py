from backend.core.exception_handler import TaxonNotFoundError
from backend.data_util.taxa_data import taxon_exists
from backend.db.schema.gbif_observations import GBIF_OBSERVATIONS_TABLE
from backend.db.schema.geometries import TEXAS_GEOMETRY_TABLE
from backend.db.schema.taxon_lineage import TAXON_LINEAGE_TABLE
from backend.db.schema.tx_taxa import TX_TAXA_TABLE
from backend.models.api import NSRank
from psycopg import AsyncConnection, sql, rows
from backend.db.queries.occurrence import create_occurrence_filter_sql
from backend.core.logging import api_logger
from backend.models.occurrence import OccurrenceFilters
from backend.models.rankings import NSMetrics


def calculate_rank(number_of_occurrences: int, range_extent: float, area_of_occupancy: int | None = None) -> NSRank:
    """
        Given the minimum key three values, calculate NatureServe-type rank of a species

        args:
            number_of_occurrences (int): Count of occurrences of a species
            range_extent (float): Range extent of a given species in km2
            area_of_occupancy (int | None): Taxon's AOO in 4km2 bins (optional)
        returns:
            ns_rank (NSRank): The taxon's conservation rank ('1'-'5' or 'u')
    """

    # If all values are 0, species is data deficient
    # NatureServe doesn't actually have this ranking. This would be presumed extinct
    if number_of_occurrences == 0 and range_extent == 0 and (area_of_occupancy == 0 or area_of_occupancy is None):
        return 'u'

    # According to IUCN, range_extent should be AT LEAST equal to area_of_occupancy
    if area_of_occupancy is not None and range_extent < area_of_occupancy:
        range_extent = area_of_occupancy

    points = 0.0
    total_weight = 0

    # Occurrence count (weight: 1)
    total_weight += 1
    if number_of_occurrences == 0:  # NatureServe Z Value
        points += 0.00
    elif 0 < number_of_occurrences <= 5:  # NatureServe A Value
        points += 0.00
    elif 5 < number_of_occurrences <= 20:  # NatureServe B Value
        points += 1.38
    elif 20 < number_of_occurrences <= 80:  # NatureServe C Value
        points += 2.75
    elif 80 < number_of_occurrences <= 300:  # NatureServe D Value
        points += 4.13
    elif 300 < number_of_occurrences:  # NatureServe E Value
        points += 5.50

    # Range extent (weight: 1)
    total_weight += 1
    if range_extent == 0:  # NatureServe Z Value
        points += 0.00
    elif 0 < range_extent <= 100:  # NatureServe A Value
        points += 0.00
    elif 100 < range_extent <= 250:  # NatureServe B Value
        points += 0.79
    elif 250 < range_extent <= 1000:  # NatureServe C Value
        points += 1.57
    elif 1000 < range_extent <= 5000:  # NatureServe D Value
        points += 2.36
    elif 5000 < range_extent <= 20000:  # NatureServe E Value
        points += 3.14
    elif 20000 < range_extent <= 200000:  # NatureServe F Value
        points += 3.93
    elif 200000 < range_extent <= 2500000:  # NatureServe G Value
        points += 4.71
    elif 2500000 < range_extent:  # NatureServe H Value
        points += 5.50

    # Including area_of_occupancy isn't suggested at a scale like this
    # It emphasizes gaps in occurrence data and tends to deflate ranks
    # Area of occupancy (weight: 2)
    if area_of_occupancy is not None:
        total_weight += 2
        # These point values are doubled, as NatureServe gives them a weight of 2
        if area_of_occupancy == 0:  # NatureServe Z Value
            points += 0.00 * 2
        elif 0 < area_of_occupancy <= 1:  # NatureServe A Value
            points += 0.00 * 2
        elif 1 < area_of_occupancy <= 2:  # NatureServe B Value
            points += 0.69 * 2
        elif 2 < area_of_occupancy <= 5:  # NatureServe C Value
            points += 1.38 * 2
        elif 5 < area_of_occupancy <= 25:  # NatureServe D Value
            points += 2.06 * 2
        elif 25 < area_of_occupancy <= 125:  # NatureServe E Value
            points += 2.75 * 2
        elif 125 < area_of_occupancy <= 500:  # NatureServe F Value
            points += 3.44 * 2
        elif 500 < area_of_occupancy <= 2500:  # NatureServe G Value
            points += 4.13 * 2
        elif 2500 < area_of_occupancy <= 12500:  # NatureServe H Value
            points += 4.81 * 2
        elif 12500 < area_of_occupancy:  # NatureServe I Value
            points += 5.50 * 2

    return _get_zero_range_rank(points / total_weight)


# This is terminology borrowed from NatureServe ranking calculator
# In this case, 'range' refers to the difference between low/high
# ranking estimates.
# With our parameters, there is no estimate range, hence 'zero_range'
def _get_zero_range_rank(three_average_score: float) -> NSRank:
    """
    Helper for calculating rank from taxon score using 3AVG method.

    Args:
        three_average_score (float): Weighted average of conservation metrics

    Returns: String 1 through 5 representing conservation rank value
    """

    if three_average_score <= 1.5:
        return '1'
    elif three_average_score <= 2.5:
        return '2'
    elif three_average_score <= 3.5:
        return '3'
    elif three_average_score <= 4.5:
        return '4'
    else:
        return '5'


# NOTE: Minimum convex polygon vs a-hull (https://help.natureserve.org/biotics/Content/Record_Management/Element_Files/Element_Ranking/ERANK_Definitions_of_Extent_of_Occurrence_and_Area_of_Occupancy.htm)
# In theory, there's a smarter way, but this is the way that's currently in-use (2026)
# Separated from router to allow command line or other direct access
async def calculate_ns_values(
    conn: AsyncConnection,
    filters: OccurrenceFilters,
    compute_occurrences: bool = True
) -> NSMetrics:
    """
        Fetch range extent area (km²), number of occurrences,
        total observation count, and area of occupancy bins (4km²)
        for a requested taxon_id.

        PRECONDITION: {occurrence_table} must contain only observations
        that already fall within the Texas boundary (region.geometry in
        this query). This function does NOT spatially filter observations
        to Texas — observation_count, number_of_occurrences, and the AOO
        bins assume the source table is pre-scoped. Only range_extent_km2
        explicitly clips to `region` (for the hull/area calculation).

        Args:
            conn (Connection): async DB connection or context manager supporting async with
            filters (OccurrenceFilters): Occurrence filters with taxon_ids being a single taxon_id
            compute_occurrences (bool = True): Whether or not to compute occurrence count (can be costly, and isn't useful for higher taxa)

        Returns:
            dict with keys 'range_extent_km2',
                           'number_of_occurrences',
                           'observation_count',
                           'area_of_occupancy_4km2_bins',
                           'area_of_occupancy_1km2_bins'
    """

    try:
        # This function should only be run on a single taxon
        if not filters.taxon_ids:
            raise ValueError("calculate_ns_values requires a taxon_id")

        if len(filters.taxon_ids) != 1:
            raise ValueError(
                f"calculate_ns_values requires exactly one taxon_id, got {len(filters.taxon_ids)}"
            )

        if not await taxon_exists(conn, filters.taxon_ids[0]):
            raise TaxonNotFoundError(
                f"Requested taxon {filters.taxon_ids[0]} not found in backbone"
            )

        taxon_id = filters.taxon_ids[0]

        # We want to run this on ONE taxon_id at a time
        # Taxon logic (including invasive filtering) is skipped in the occurrence filter and added to the query
        occurrence_filter = create_occurrence_filter_sql(
            filters, skip_taxa=True)

        if compute_occurrences:
            obs_source = sql.SQL("""
                ( SELECT
                    geometry_4326,
                    k4,
                    k1,
                    ST_ClusterDBSCAN(geometry_5070, eps := 1000, minpoints := 1) OVER () AS cluster_id
                        FROM filtered_obs
                    ) clustered
            """)
            occ_expression = sql.SQL('COUNT(DISTINCT cluster_id)')
        else:
            obs_source = sql.SQL('filtered_obs')
            occ_expression = sql.SQL('NULL::bigint')

        query = sql.SQL("""
            WITH matching_taxa AS MATERIALIZED (
                SELECT DISTINCT(tl.accepted_taxon_key)
                FROM {taxon_lineage} tl
                LEFT JOIN {taxa_table} t on t.taxon_id = tl.accepted_taxon_key
                WHERE
                    (
                        ancestor_id = {taxon_id}
                        AND COALESCE(t.us_invasive, false) = false
                    )
                    OR tl.accepted_taxon_key = {taxon_id}
            ),
            filtered_obs AS (
                SELECT
                    {occurrence_table}.geometry_4326,
                    {occurrence_table}.geometry_5070,
                    round(ST_X({occurrence_table}.geometry_5070) / 2000)::bigint * 100000
                        + round(ST_Y({occurrence_table}.geometry_5070) / 2000)::bigint AS k4,
                    round(ST_X({occurrence_table}.geometry_5070) / 1000)::bigint * 100000
                        + round(ST_Y({occurrence_table}.geometry_5070) / 1000)::bigint AS k1
                FROM {occurrence_table}
                JOIN matching_taxa t
                    ON {occurrence_table}.accepted_taxon_key = t.accepted_taxon_key
                WHERE {occurrence_filter}
            ),
            region AS (
                SELECT geometry
                FROM {tx_table}
                WHERE state = 'Texas'
            ),
            agg_values AS (
                SELECT
                    COUNT(*) AS observation_count,
                    {occ_expression} AS number_of_occurrences,
                    COUNT(DISTINCT k4) AS a4_cells,
                    COUNT(DISTINCT k1) AS a1_cells,
                    ST_Collect(geometry_4326) AS geom_collection
                FROM {obs_source}
            ),
            -- While precise to an acceptable degree, ConvexHull run on a projection isn't PERFECT
            hull AS (
                SELECT ST_ConvexHull(geom_collection) AS geometry
                FROM agg_values
            )
            SELECT
                COALESCE(
                    ST_Area(
                        ST_Transform(
                            ST_Intersection(hull.geometry, region.geometry),
                            5070
                        )
                    ) / 1e6,
                    0
                ) AS range_extent_km2,
                agg_values.observation_count,
                agg_values.number_of_occurrences,
                agg_values.a4_cells AS area_of_occupancy_4km2_bins,
                agg_values.a1_cells AS area_of_occupancy_1km2_bins
            FROM agg_values, hull, region
        """).format(
            tx_table=sql.Identifier(TEXAS_GEOMETRY_TABLE.name),
            taxa_table=sql.Identifier(TX_TAXA_TABLE.name),
            taxon_lineage=sql.Identifier(TAXON_LINEAGE_TABLE.name),
            taxon_id=sql.Literal(taxon_id),
            occurrence_table=sql.Identifier(GBIF_OBSERVATIONS_TABLE.name),
            occurrence_filter=occurrence_filter,
            obs_source=obs_source,
            occ_expression=occ_expression
        )

        # Using raw cursor for setting local work mem
        async with conn.cursor(row_factory=rows.class_row(NSMetrics)) as cur:
            await cur.execute("SET LOCAL work_mem = '64MB'")
            await cur.execute(query)
            result = await cur.fetchone()
            if not result:
                raise RuntimeError(
                    "NS metrics query returned no rows"
                )
            return result
    except Exception as e:
        api_logger.exception(e)
        raise
