
import os
from psycopg2 import connect
from contextlib import closing
from dotenv import load_dotenv
from flask import Flask
from flask_wtf.csrf import CSRFProtect

load_dotenv()

csrf = CSRFProtect()

# Database configuration
database = os.getenv("DATABASE")
db_user = os.getenv("PGUSER")
db_password = os.getenv("PGPASSWORD")
db_port = int(os.getenv("PGPORT", 5432))
db_host = os.getenv("PGHOST")

secret_key = os.getenv("SECRET_KEY")


def create_app():
    """Creates a Flask application with required configurations."""

    app = Flask(__name__)

    app.config["SECRET_KEY"] = secret_key

    # Database configuration
    app.config["DATABASE"] = database
    app.config["PGUSER"] = db_user
    app.config["PGPASSWORD"] = db_password
    app.config["PGHOST"] = db_host
    app.config["PGPORT"] = db_port

    # Email configuration
    app.config["MAIL_SERVER"] = os.getenv("SMTP_SERVER")
    app.config["MAIL_PORT"] = int(os.getenv("SMTP_PORT", 587))
    app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
    app.config["MAIL_PASSWORD"] = os.getenv("FROM_MAIL_PASSWORD")
    app.config["MAIL_DEFAULT_SENDER"] = os.getenv("FROM_MAIL")

    app.config["MAIL_USE_TLS"] = True
    app.config["MAIL_USE_SSL"] = False

    csrf.init_app(app)

    from .routes import route_bp, email

    email.init_app(app)

    app.register_blueprint(route_bp, url_prefix="/")

    # Create database tables
    with closing(connect(
        database=database,
        user=db_user,
        password=db_password,
        host=db_host,
        port=db_port,
        sslmode="disable",
        connect_timeout=10
    )) as conn:

        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS customers (
                        email_id VARCHAR(200) PRIMARY KEY,
                        name VARCHAR(100) NOT NULL
                    );
                """)

    return app
