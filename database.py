
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    """Create a secure connection to the Neon PostgreSQL database."""

    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing from .env")

    return psycopg.connect(
        DATABASE_URL,
        connect_timeout=10
    )


def init_db():
    """Create ORION database tables if they do not already exist."""

    create_tables = """
    CREATE TABLE IF NOT EXISTS users (
        id BIGSERIAL PRIMARY KEY,
        display_name VARCHAR(100) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS conversations (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id BIGINT NOT NULL REFERENCES users(id)
            ON DELETE CASCADE,
        title VARCHAR(255) DEFAULT 'New Chat',
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS messages (
        id BIGSERIAL PRIMARY KEY,
        conversation_id UUID NOT NULL
            REFERENCES conversations(id) ON DELETE CASCADE,
        role VARCHAR(20) NOT NULL
            CHECK (role IN ('user', 'assistant', 'system')),
        content TEXT NOT NULL,
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS user_preferences (
        user_id BIGINT PRIMARY KEY REFERENCES users(id)
            ON DELETE CASCADE,
        language VARCHAR(50) DEFAULT 'English',
        theme VARCHAR(30) DEFAULT 'dark',
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_conversations_user_id
        ON conversations(user_id);

    CREATE INDEX IF NOT EXISTS idx_messages_conversation_id
        ON messages(conversation_id);
    """

    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(create_tables)

        print("SUCCESS: ORION database tables created!")

    except Exception as error:
        print("DATABASE INITIALIZATION FAILED")
        print(f"{type(error).__name__}: {error}")


if __name__ == "__main__":
    init_db()
