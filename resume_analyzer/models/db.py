"""
models/db.py
-------------
Lightweight MySQL connection-pool wrapper used by every model module.
Centralizing connection handling here avoids repeating boilerplate and
makes it simple to swap drivers later if needed.
"""

import logging
import mysql.connector
from mysql.connector import pooling, Error as MySQLError

logger = logging.getLogger(__name__)

_pool = None


def init_db(app):
    """Initialize the MySQL connection pool using the Flask app config."""
    global _pool
    try:
        _pool = pooling.MySQLConnectionPool(
            pool_name="resume_analyzer_pool",
            pool_size=10,
            pool_reset_session=True,
            host=app.config["MYSQL_HOST"],
            port=app.config["MYSQL_PORT"],
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            database=app.config["MYSQL_DATABASE"],
            ssl_ca="ca.pem",
            autocommit=False,
        )
        logger.info("MySQL connection pool initialized successfully.")
    except MySQLError as err:
        logger.error("Failed to initialize MySQL connection pool: %s", err)
        raise


def get_connection():
    """Return a connection from the pool. Caller is responsible for closing it."""
    if _pool is None:
        raise RuntimeError("Database pool not initialized. Call init_db(app) first.")
    return _pool.get_connection()


class DBCursor:
    """
    Context manager that yields a (connection, cursor) pair and handles
    commit / rollback / cleanup automatically.

    Usage:
        with DBCursor() as (conn, cursor):
            cursor.execute("SELECT * FROM users WHERE id=%s", (user_id,))
            row = cursor.fetchone()
    """

    def __init__(self, dictionary=True, commit=False):
        self.dictionary = dictionary
        self.commit = commit
        self.conn = None
        self.cursor = None

    def __enter__(self):
        self.conn = get_connection()
        self.cursor = self.conn.cursor(dictionary=self.dictionary)
        return self.conn, self.cursor

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is None and self.commit:
                self.conn.commit()
            elif exc_type is not None:
                self.conn.rollback()
        finally:
            self.cursor.close()
            self.conn.close()
        # Returning False re-raises any exception that occurred
        return False
