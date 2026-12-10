"""Placement Portal Django project package."""

try:
    import pymysql

    pymysql.install_as_MySQLdb()
except ImportError:
    # PyMySQL is optional when running with the SQLite fallback.
    pass
