
import base64
import binascii
import json
import os
import re
from datetime import timedelta

from dotenv import load_dotenv
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    stream_with_context,
    session
)
from werkzeug.utils import secure_filename

load_dotenv()

from assistant import process_command, stream_gemini
from pdf_reader import extract_pdf_text
from auth import register_user, login_user


app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from .env")


app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv(
        "COOKIE_SECURE", "false"
    ).lower() == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    MAX_CONTENT_LENGTH=13 * 1024 * 1024
)


MAX_DOCUMENT_LENGTH = 40000
MAX_IMAGES = 3
MAX_IMAGE_SIZE = 3 * 1024 * 1024

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp"
}

DATA_URL_PATTERN = re.compile(
    r"^data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=\r\n]+)$"
)


# -------------------------
# HOME
# -------------------------

@app.route("/")
def home():
    return render_template("index.html")


# -------------------------
# AUTHENTICATION
# -------------------------

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    display_name = data.get("display_name", "")
    email = data.get("email", "")
    password = data.get("password", "")

    if not all(
        isinstance(value, str)
        for value in (display_name, email, password)
    ):
        return jsonify({
            "success": False,
            "error": "Invalid registration details."
        }), 400

    try:
        result = register_user(
            display_name,
            email,
            password
        )

        if not result["success"]:
            message = result.get(
                "message",
                "Registration failed."
            )

            return jsonify({
                "success": False,
                "error": message
            }), (
                409 if "already exists" in message.lower()
                else 400
            )

        session.clear()
        session.permanent = True
        session["user"] = result["user"]

        return jsonify({
            "success": True,
            "message": result.get(
                "message",
                "Account created."
            ),
            "user": result["user"]
        }), 201

    except Exception:
        app.logger.exception("Registration error")

        return jsonify({
            "success": False,
            "error": "Unable to create your account."
        }), 500


@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "success": False,
            "error": "Invalid login details."
        }), 400

    try:
        result = login_user(email, password)

        if not result["success"]:
            return jsonify({
                "success": False,
                "error": result.get(
                    "message",
                    "Login failed."
                )
            }), 401

        session.clear()
        session.permanent = True
        session["user"] = result["user"]

        return jsonify({
            "success": True,
            "message": "Login successful.",
            "user": result["user"]
        })

    except Exception:
        app.logger.exception("Login error")

        return jsonify({
            "success": False,
            "error": "Unable to complete login."
        }), 500


@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "success": True,
        "message": "Signed out successfully."
    })


@app.route("/me")
def current_user():

    user = session.get("user")

    return jsonify({
        "authenticated": bool(user),
        "user": user
    })


# -------------------------
# PDF UPLOAD
# -------------------------

@app.route("/upload_pdf", methods=["POST"])
def upload_pdf():

    if "file" not in request.files:
        return jsonify({
            "error": "Select a PDF file."
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "error": "No file selected."
        }), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({
            "error": "Only PDF files are supported."
        }), 400

    filename = secure_filename(file.filename)

    if not filename:
        return jsonify({
            "error": "Invalid filename."
        }), 400

    document_text, error = extract_pdf_text(file)

    if error:
        return jsonify({
            "error": error
        }), 400

    return jsonify({
        "filename": filename,
        "document_text": document_text[:MAX_DOCUMENT_LENGTH],
        "message": "PDF processed successfully."
    })


# -------------------------
# IMAGE VALIDATION
# -------------------------

def decode_images(raw_images):

    if raw_images is None:
        return []

    if not isinstance(raw_images, list):
        raise ValueError("Invalid image upload.")

    if len(raw_images) > MAX_IMAGES:
        raise ValueError("You can attach up to 3 images.")

    signatures = {
        "image/jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
        "image/png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": lambda b: (
            len(b) >= 12
            and b[:4] == b"RIFF"
            and b[8:12] == b"WEBP"
        )
    }

    decoded = []

    for item in raw_images:

        if not isinstance(item, dict):
            raise ValueError("Invalid image data.")

        data_url = item.get("data_url", "")

        if not isinstance(data_url, str):
            raise ValueError("Invalid image data.")

        match = DATA_URL_PATTERN.fullmatch(data_url)

        if not match:
            raise ValueError("Use JPG, PNG or WEBP images.")

        mime_type, encoded = match.groups()

        if mime_type not in ALLOWED_IMAGE_TYPES:
            raise ValueError("Unsupported image format.")

        try:
            image_bytes = base64.b64decode(
                encoded,
                validate=True
            )
        except (binascii.Error, ValueError):
            raise ValueError("Unable to read the image.")

        if not image_bytes:
            raise ValueError("The image is empty.")

        if len(image_bytes) > MAX_IMAGE_SIZE:
            raise ValueError(
                "Each image must be 3 MB or smaller."
            )

        if not signatures[mime_type](image_bytes):
            raise ValueError(
                "Image file contents do not match its format."
            )

        name = item.get("name", "uploaded-image")

        if not isinstance(name, str):
            name = "uploaded-image"

        decoded.append({
            "name": secure_filename(name)[:120] or "uploaded-image",
            "mime_type": mime_type,
            "data": image_bytes
        })

    return decoded


# -------------------------
# REQUEST VALIDATION
# -------------------------

def get_request_data():

    data = request.get_json(silent=True) or {}

    command = data.get("command", "")
    history = data.get("history", [])
    document_context = data.get("document_context", "")

    if not isinstance(command, str):
        raise ValueError("Invalid question format.")

    if not isinstance(history, list):
        history = []

    if not isinstance(document_context, str):
        document_context = ""

    clean_history = []

    for message in history[-12:]:

        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        clean_history.append({
            "role": role,
            "content": content[:6000]
        })

    images = decode_images(data.get("images", []))

    command = command.strip()
    document_context = document_context[:MAX_DOCUMENT_LENGTH]

    if not command and not images:
        raise ValueError(
            "Enter a question or attach an image."
        )

    return command, clean_history, document_context, images


# -------------------------
# NORMAL CHAT
# -------------------------

@app.route("/process", methods=["POST"])
def process():

    try:
        command, history, document_context, images = (
            get_request_data()
        )

        response = process_command(
            command,
            history,
            document_context,
            images
        )

        return jsonify({
            "response": response
        })

    except ValueError as error:
        return jsonify({
            "response": str(error)
        }), 400

    except Exception:
        app.logger.exception("Chat error")

        return jsonify({
            "response": "Something went wrong. Please try again."
        }), 500


# -------------------------
# STREAMING CHAT
# -------------------------

@app.route("/stream", methods=["POST"])
def stream():

    try:
        command, history, document_context, images = (
            get_request_data()
        )

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    @stream_with_context
    def generate():

        try:
            for chunk in stream_gemini(
                command,
                history,
                document_context,
                images
            ):

                if chunk:
                    yield "data: " + json.dumps({
                        "text": chunk
                    }) + "\n\n"

        except GeneratorExit:
            app.logger.info("Client disconnected from chat stream")
            raise

        except Exception:
            app.logger.exception("Streaming error")

            yield "data: " + json.dumps({
                "error": (
                    "Response generation failed. "
                    "Please try again."
                )
            }) + "\n\n"

        finally:
            yield "data: [DONE]\n\n"

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive"
        }
    )


# -------------------------
# FILE SIZE ERROR
# -------------------------

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": (
            "Upload too large. "
            "Check the PDF and image size limits."
        )
    }), 413


# -------------------------
# RUN APPLICATION
# -------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        threaded=True
    )
    