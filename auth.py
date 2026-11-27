
import re

import psycopg
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_connection


def validate_registration(display_name, email, password):
    """Validate registration details."""

    if not display_name or not display_name.strip():
        return "Please enter your name."

    if len(display_name.strip()) > 100:
        return "Name must be 100 characters or fewer."

    if not email or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()
    ):
        return "Please enter a valid email address."

    if not password or len(password) < 8:
        return "Password must contain at least 8 characters."

    if len(password) > 128:
        return "Password must be 128 characters or fewer."

    return None


def register_user(display_name, email, password):
    """Create a new ORION user account."""

    error = validate_registration(display_name, email, password)

    if error:
        return {"success": False, "message": error}

    display_name = display_name.strip()
    email = email.strip().lower()
    password_hash = generate_password_hash(password)

    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (display_name, email, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING id, display_name, email
                    """,
                    (display_name, email, password_hash)
                )

                user = cursor.fetchone()

                cursor.execute(
                    """
                    INSERT INTO user_preferences (user_id)
                    VALUES (%s)
                    """,
                    (user[0],)
                )

        return {
            "success": True,
            "message": "Account created successfully.",
            "user": {
                "id": user[0],
                "display_name": user[1],
                "email": user[2]
            }
        }

    except psycopg.errors.UniqueViolation:
        return {
            "success": False,
            "message": "An account with this email already exists."
        }


def login_user(email, password):
    """Authenticate an existing ORION user."""

    if not email or not password:
        return {
            "success": False,
            "message": "Please enter your email and password."
        }

    email = email.strip().lower()

    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, display_name, email, password_hash
                    FROM users
                    WHERE email = %s
                    """,
                    (email,)
                )

                user = cursor.fetchone()

        if not user or not check_password_hash(user[3], password):
            return {
                "success": False,
                "message": "Invalid email or password."
            }

        return {
            "success": True,
            "message": "Login successful.",
            "user": {
                "id": user[0],
                "display_name": user[1],
                "email": user[2]
            }
        }

    except Exception:
        return {
            "success": False,
            "message": "Unable to complete login. Please try again."
        }
