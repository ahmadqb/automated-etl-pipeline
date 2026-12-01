import os
from sqlalchemy import create_engine

try:
    from dotenv import load_dotenv
    load_dotenv()          # laptop: read values from .env
except ImportError:
    pass                   # Jenkins: values come from docker-compose


def get_engine():
    user = os.environ['POSTGRES_USER']
    password = os.environ['POSTGRES_PASSWORD']
    db = os.environ['POSTGRES_DB']
    host = os.getenv('DB_HOST', 'localhost')
    port = os.getenv('DB_PORT', '5433')
    return create_engine(f'postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}')