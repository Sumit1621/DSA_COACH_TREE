"""Shared PostgreSQL connection settings for ingestion and retrieval."""
import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

load_dotenv()

MODEL_NAME = "all-MiniLM-L6-v2"


def connect(with_vector=True):
    """
    Open a connection.

    with_vector=False is only for first-time setup: pgvector's types cannot
    be registered until CREATE EXTENSION has been run.
    """
    password = os.getenv("DB_PASSWORD")
    if not password:
        raise ValueError("DB_PASSWORD is not set in the .env file.")

    connection = psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME", "dsa_coach_tree"),
        user=os.getenv("DB_USER", "postgres"),
        password=password,
        connect_timeout=5,
    )
    if with_vector:
        try:
            register_vector(connection)
        except Exception:
            connection.close()
            raise
    return connection
