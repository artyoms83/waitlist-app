import os
from flask import Flask, render_template, request, abort
from dotenv import load_dotenv
from supabase import create_client, Client
import resend

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
APP_PASSWORD = os.getenv("APP_PASSWORD")

resend.api_key = RESEND_API_KEY

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = Flask(__name__)


def is_valid_email(email: str) -> bool:
    if not email:
        return False
    return "@" in email and "." in email


def send_confirmation_email(to_email: str) -> None:
    resend.Emails.send({
        "from": "noreply@boneforge.dev",
        "to": to_email,
        "subject": "You're on the list",
        "html": "<p>Thanks for joining. We'll be in touch.</p>",
    })


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/join", methods=["POST"])
def join():
    email = (request.form.get("email") or "").strip().lower()

    if not is_valid_email(email):
        return render_template(
            "index.html",
            message="Please enter a valid email",
            status="error",
        )

    try:
        existing = (
            supabase.table("waitlist")
            .select("email")
            .eq("email", email)
            .execute()
        )
        if existing.data:
            return render_template(
                "index.html",
                message="You're already on the list",
                status="info",
            )

        supabase.table("waitlist").insert({"email": email}).execute()

        try:
            send_confirmation_email(email)
        except Exception as e:
            app.logger.warning(f"Failed to send confirmation email: {e}")

        return render_template(
            "index.html",
            message="You're on the list. Check your inbox.",
            status="success",
        )

    except Exception as e:
        app.logger.error(f"Signup error: {e}")
        return render_template(
            "index.html",
            message="Something went wrong. Please try again.",
            status="error",
        )


@app.route("/admin", methods=["GET"])
def admin():
    password = request.args.get("password", "")
    if not APP_PASSWORD or password != APP_PASSWORD:
        abort(401)

    try:
        result = (
            supabase.table("waitlist")
            .select("email, created_at")
            .order("created_at", desc=True)
            .execute()
        )
        rows = result.data or []
    except Exception as e:
        app.logger.error(f"Admin fetch error: {e}")
        rows = []

    return render_template("admin.html", rows=rows, count=len(rows))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
