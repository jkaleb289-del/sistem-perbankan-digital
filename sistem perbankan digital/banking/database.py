import mysql.connector
from flask import current_app, g


def get_db():
    """Get the MySQL connection associated with the current request."""
    if "db" not in g:
        g.db = mysql.connector.connect(**current_app.config["DB_CONFIG"])
    return g.db


def close_db(_error=None):
    """Close the request's database connection, if one was opened."""
    database = g.pop("db", None)
    if database is not None and database.is_connected():
        database.close()


def query_all(sql, params=()):
    """Run a parameterized query and return all rows as dictionaries."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def query_one(sql, params=()):
    """Return the first row from a parameterized query, or None."""
    rows = query_all(sql, params)
    return rows[0] if rows else None
