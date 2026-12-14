"""Initialise a HOSTED MySQL database (Render needs an external free MySQL:
Railway or TiDB Cloud) with the PlaciTrack schema + demo seed.

Run from the placitrack folder with the hosted DB settings in env vars:

    $env:DB_HOST = "<host from Railway/TiDB>"
    $env:DB_PORT = "3306"
    $env:DB_USER = "<user>"
    $env:DB_PASSWORD = "<password>"
    $env:DB_NAME = "<database>"        # must already exist on the host
    $env:DB_SSL = "1"
    E:/claude-lab/hackkit/.venv/Scripts/python.exe database/init_remote.py

Safe to re-run: aborts if the app_user table already exists. Local Docker
MySQL does not need this script (see README "Run it").
"""
import os
import ssl
import sys

import pymysql
from pymysql.constants import CLIENT

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def connect():
    kwargs = dict(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3307")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", "placetrack_root"),
        database=os.environ.get("DB_NAME", "placetrack_db"),
        autocommit=True,
        client_flag=CLIENT.MULTI_STATEMENTS,
    )
    if os.environ.get("DB_SSL"):
        kwargs["ssl"] = ssl._create_unverified_context()
    return pymysql.connect(**kwargs)


def schema_script():
    """schema.sql adapted for API import into an existing database:
    drop the CREATE/DROP DATABASE + USE lines and the mysql-CLI DELIMITER
    markers (triggers/procedures keep their BEGIN...END bodies)."""
    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    kept = []
    for line in lines:
        head = line.strip().upper()
        if head.startswith(("DELIMITER", "DROP DATABASE", "CREATE DATABASE", "USE ")):
            continue
        kept.append(line.rstrip())
    return "\n".join(kept).replace("END //", "END;")


def main():
    conn = connect()
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES LIKE 'app_user'")
        if cur.fetchone():
            raise SystemExit("app_user already exists; nothing to do (schema already applied).")
        cur.execute(schema_script())
        while cur.nextset():
            pass
        cur.execute("SHOW TABLES")
        tables = sorted(row[0] for row in cur.fetchall())
    conn.close()
    print("Tables created:", ", ".join(tables))

    import seed
    seed.main()
    print("Hosted database ready. Set the same DB_* env vars on the web service.")


if __name__ == "__main__":
    main()
