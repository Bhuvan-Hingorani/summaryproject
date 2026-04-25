import os
import mysql.connector

def get_connection():
    """
    Returns a MySQL connection using environment variables.
    Set these before running:
        DB_HOST, DB_USER, DB_PASSWORD, DB_NAME
    """
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "summary_app")
    )
