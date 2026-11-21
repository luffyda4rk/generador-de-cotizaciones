"""Controlador del panel principal."""
from __future__ import annotations

from flask import Blueprint, render_template

from models import quote as quote_model

bp = Blueprint("main", __name__)


@bp.get("/")
def dashboard():
    stats = quote_model.dashboard_stats()
    recent = quote_model.list_quotes(limit=6)
    return render_template("dashboard.html", stats=stats, recent=recent)
