"""Punto de entrada de la aplicación Cotizador.

Arquitectura MVC:
* Modelos:      ``models/``       (SQLite, reglas de persistencia)
* Vistas:       ``views/``        (plantillas Jinja2)
* Controladores:``controllers/``  (rutas Flask)
* Servicios:    ``services/``     (cálculos, PDF, Word, imágenes)
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from flask import Flask, render_template

from config import BASE_DIR, Config
from controllers.client_controller import bp as clients_bp
from controllers.main_controller import bp as main_bp
from controllers.quote_controller import bp as quotes_bp
from controllers.seller_controller import bp as sellers_bp
from controllers.settings_controller import bp as settings_bp
from models import company as company_model
from models import quote as quote_model
from models.database import init_app as init_db_app
from models.database import init_db
from services import presentation


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__, template_folder="views")
    app.config.from_object(config_object)

    data_dir = Path(app.config["DATABASE"]).parent
    data_dir.mkdir(parents=True, exist_ok=True)
    for sub in app.config.get("UPLOAD_SUBDIRS", ()):
        (Path(app.config["UPLOAD_ROOT"]) / sub).mkdir(parents=True, exist_ok=True)

    init_db_app(app)
    with app.app_context():
        init_db()

    app.register_blueprint(main_bp)
    app.register_blueprint(quotes_bp)
    app.register_blueprint(clients_bp)
    app.register_blueprint(sellers_bp)
    app.register_blueprint(settings_bp)

    @app.context_processor
    def inject_globals():
        company = company_model.get_company()
        return {
            "company": company,
            "company_initials": presentation.initials(company.get("name") or ""),
            "statuses": quote_model.STATUSES,
            "today_iso": date.today().isoformat(),
            "current_year": date.today().year,
            "currencies": presentation.CURRENCIES,
        }

    @app.template_filter("money")
    def money_filter(value, currency: str = "COP"):
        return presentation.money(value, currency)

    @app.template_filter("fecha")
    def date_filter(value):
        return presentation.fmt_date(value)

    @app.template_filter("porcentaje")
    def percent_filter(value):
        return presentation.percent(value)

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Página no encontrada"), 404

    @app.errorhandler(413)
    def too_large(_error):
        return (
            render_template(
                "error.html",
                code=413,
                message="El archivo supera el tamaño máximo permitido (12 MB).",
            ),
            413,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
