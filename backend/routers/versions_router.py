from fastapi import APIRouter, Request

from backend.data_util.execute_psql_query import execute_psql_query
from backend.db.queries.meta_queries import BACKBONE_DATASET, OBSERVATIONS_DATASET
from backend.db.schema.dataset_versions import DATA_VERSIONS_TABLE
from backend.models.api import DatasetVersionInfo
from psycopg import sql


db_versions_router = APIRouter()


@db_versions_router.get('/get_dataset_versions', response_model=list[DatasetVersionInfo])
async def get_dataset_versions(request: Request) -> list[DatasetVersionInfo]:
    """
    Get dataset version info (including time last updated and DOI) for our occurrence and backbone datasets.
    """

    query = sql.SQL("""
        SELECT dataset_name, last_updated_at, doi 
        FROM {dataset_versions_table}
        WHERE dataset_name IN ({backbone_dataset}, {observations_dataset})
    """).format(
        dataset_versions_table=sql.Identifier(DATA_VERSIONS_TABLE.name),
        backbone_dataset=sql.Literal(BACKBONE_DATASET),
        observations_dataset=sql.Literal(OBSERVATIONS_DATASET)

    )

    async with request.app.state.db_pool.connection() as conn:
        result = await execute_psql_query(conn, query, fetch='all', dict_cursor=True)

    return [DatasetVersionInfo(**d) for d in result or []]
