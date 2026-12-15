# PostgreSQL settings class
from pydantic_settings import BaseSettings
from psycopg import adapt


# PostgreSQL
class PostgresSettings(BaseSettings):
    name: str
    user: str
    password: str
    host: str = 'localhost'
    port: int = 5432
