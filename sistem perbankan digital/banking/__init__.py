from pathlib import Path

from flask import Flask, redirect, request, session, url_for
from flask_wtf.csrf import CSRFProtect

from banking.admin import admin_bp
from banking.auth import auth_bp
from banking.commands import reset_password
from banking.config import configure_app
from banking.customers import customers_bp
from banking.database import close_db, get_db, query_one
from banking.formatting import register_template_filters


csrf = CSRFProtect()


def create_app():
    """Create the Flask application and register its modules."""
    project_root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(project_root / "templates"),
        static_folder=str(project_root / "static"),
    )
    configure_app(app)
    csrf.init_app(app)
    app.teardown_appcontext(close_db)
    register_template_filters(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(customers_bp)
    app.cli.add_command(reset_password)

    @app.before_request
    def enforce_account_access():
        account_id = session.get("id_akun")
        if not account_id or request.endpoint == "static":
            return None

        account = query_one(
            """
            SELECT status_akun, wajib_ganti_password
            FROM akun_login
            WHERE id_akun = %s
            """,
            (account_id,),
        )
        get_db().commit()
        if not account or account["status_akun"] != "aktif":
            session.clear()
            return redirect(url_for("auth.login"))
        if account["wajib_ganti_password"]:
            session["must_change_password"] = True
        if session.get("must_change_password") and request.endpoint not in {
            "auth.change_password",
            "auth.logout",
        }:
            return redirect(url_for("auth.change_password"))
        return None

    return app
