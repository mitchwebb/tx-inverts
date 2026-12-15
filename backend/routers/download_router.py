# Download related API endpoints
from typing import AsyncIterator, Literal, TypedDict
from psycopg_pool import AsyncConnectionPool
from backend.config import get_settings
from backend.db.queries.dwc import DWC_TAXA_SELECT_CLAUSE
from backend.db.schema.tx_taxa import TX_TAXA_TABLE
from backend.models.api import DownloadRequestParams
from fastapi import APIRouter, HTTPException, Request, responses
from psycopg import sql, AsyncConnection
from backend.data_util.execute_psql_query import execute_psql_query
from backend.core.logging import api_logger
import pandas as pd
import io


download_router = APIRouter()

settings = get_settings()


async def download_table_and_stream(
    pool: AsyncConnectionPool,
    query: sql.Composable,
    format: Literal['csv', 'tsv'],
) -> AsyncIterator[bytes]:
    """
    Stream query results from Postgres using COPY TO STDOUT.

    Uses psycopg's async COPY protocol to avoid buffering the full result set
    in memory, yielding chunks as they arrive from the database.

    Args:
        pool: The async connection pool to acquire a connection from.
        query: A composable psycopg SQL query to copy results from.
        format: Output format.

    Yields:
        Raw bytes chunks of the query result in the requested format with a header row.
        Errors after streaming begins are raised mid-iteration and may not return a clean error status.
    """
    delimiter = sql.Literal('\t' if format == 'tsv' else ',')
    copy_sql = sql.SQL("""
        COPY ({query}) TO STDOUT
        WITH (
            FORMAT CSV,
            DELIMITER {delimiter},
            HEADER TRUE
        )
    """).format(
        query=query,
        delimiter=delimiter
    )
    async with pool.connection() as conn:
        # Using raw cursor here for copy
        async with conn.cursor() as cur:
            async with cur.copy(copy_sql) as copy:
                async for chunk in copy:
                    yield bytes(chunk)


class DownloadEstimate(TypedDict):
    size_estimate: int
    row_count: int


SAMPLE_SIZE = 10_000


def _copy_sql(query: sql.Composable, format: Literal['csv', 'tsv']) -> sql.Composed:
    """Build the COPY statement used for every export and size estimate."""
    delimiter = '\t' if format == 'tsv' else ','
    return sql.SQL(
        "COPY ({query}) TO STDOUT WITH (FORMAT CSV, DELIMITER {delimiter}, HEADER TRUE)"
    ).format(query=query, delimiter=sql.Literal(delimiter))


# Although this could be adjusted to allow for csv estimation, we aren't allowing csv output
async def estimate_tsv_download_size(conn: AsyncConnection, query: sql.Composed) -> DownloadEstimate:
    """
    Estimate the byte size and row count of a TSV export for a given query.

    Runs a full COUNT(*) then samples 10000 rows to compute average row size.
    This sampling method varies in accuracy, especially when row sizes vary widely.

    Args:
        conn: Active async Postgres connection.
        query: Composed SQL query whose output will be estimated.

    Returns:
        size_estimate: Estimated total size in bytes, including header.
        row_count: Exact row count from COUNT(*).
    """

    # Full COUNT(*) is acceptable here: the query completes in a few seconds at most
    count_query = sql.SQL(
        "SELECT COUNT(*) FROM ({query}) AS t").format(query=query)
    result = await execute_psql_query(conn, count_query, fetch='one')
    total_rows = result[0] if result is not None else 0
    if total_rows == 0:
        return {'size_estimate': 0, 'row_count': 0}

    sample_query = sql.SQL(
        "SELECT * FROM ({query}) AS t ORDER BY random() LIMIT {limit}"
    ).format(query=query, limit=sql.Literal(SAMPLE_SIZE))

    # Only lengths are needed, so chunks are counted and discarded.
    # `head` collects bytes only until the header's newline is found.
    total_bytes = 0
    header_bytes: int | None = None
    head = bytearray()

    async with conn.cursor() as cur:
        async with cur.copy(_copy_sql(sample_query, 'tsv')) as copy:
            async for chunk in copy:
                total_bytes += len(chunk)
                if header_bytes is None:
                    scanned = len(head)
                    head += chunk
                    newline = head.find(b'\n', scanned)
                    if newline != -1:
                        header_bytes = newline + 1

    if header_bytes is None:
        raise RuntimeError('COPY output contained no header row')

    sampled_rows = min(total_rows, SAMPLE_SIZE)
    avg_row_bytes = (total_bytes - header_bytes) / sampled_rows

    return {
        'size_estimate': round(total_rows * avg_row_bytes + header_bytes),
        'row_count': total_rows,
    }


@download_router.post('/get_ranked_taxa_download', response_model=None)
async def get_ranked_taxa_download(
    params: DownloadRequestParams,
    request: Request,
) -> responses.StreamingResponse | DownloadEstimate | None:
    """
    Download species/subspecies matching the given taxon IDs as a TSV.

    Matches on taxon_id or accepted_name_usage_id. Returns a size estimate
    instead of streaming if params.estimate is True.

    Args:
        params (DownloadRequestParams): Request parameters including taxon_ids and estimate flag.
        request (Request): FastAPI request, used to access the db pool.

    Returns:
        StreamingResponse of the TSV, or a dict with size_estimate and row_count.
    """

    taxon_ids = params.taxon_ids
    get_estimate = params.get_estimate

    query = sql.SQL("""
        {dwc_taxa_select_clause}
        WHERE (
            {taxa_table}.taxon_id = ANY({taxon_ids}) OR
            {taxa_table}.accepted_name_usage_id = ANY({taxon_ids})
        )
        AND
            taxon_rank IN ('species', 'subspecies')
    """).format(
        dwc_taxa_select_clause=DWC_TAXA_SELECT_CLAUSE,
        taxa_table=sql.Identifier(TX_TAXA_TABLE.name),
        taxon_ids=sql.Literal(taxon_ids),
    )

    try:
        if get_estimate:
            async with request.app.state.db_pool.connection() as conn:
                return await estimate_tsv_download_size(conn, query)
        else:
            return responses.StreamingResponse(
                download_table_and_stream(request.app.state.db_pool,
                                          query, format='tsv'),
                media_type='text/tab-separated-values',
                headers={
                    'Content-Disposition': 'attachment; filename=taxa_download.tsv'
                }
            )
    except Exception as e:
        api_logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))
