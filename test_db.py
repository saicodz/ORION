
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("ERROR: DATABASE_URL not found in .env")
else:
    try:
        with psycopg.connect(
            DATABASE_URL,
            connect_timeout=10
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT current_database(), current_user;"
                )
                database, user = cur.fetchone()

        print("SUCCESS: Connected to Neon PostgreSQL!")
        print(f"Database: {database}")
        print(f"Role: {user}")

    except Exception as error:
        print("DATABASE CONNECTION FAILED")
        print(f"Error: {type(error).__name__}: {error}")
