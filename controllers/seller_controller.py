"""Controlador de vendedores / asesores comerciales."""
from __future__ import annotations

from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from models import seller as seller_model

bp = Blueprint("sellers", __name__, url_prefix="/vendedores")


@bp.get("/")
def index():
    query = (request.args.get("q") or "").strip()
    sellers = seller_model.list_sellers(query or None)
    return render_template("sellers/index.html", sellers=sellers, query=query)


@bp.get("/nuevo")
def new():
    return render_template(
        "sellers/form.html",
        seller=None,
        next=request.args.get("next") or "",
    )


@bp.post("/nuevo")
def create():
    seller_id = seller_model.create_seller(request.form)
    flash("Vendedor creado correctamente.", "success")
    if request.form.get("next") == "quote":
        return redirect(url_for("quotes.new", vendedor=seller_id))
    return redirect(url_for("sellers.index"))


@bp.get("/<int:seller_id>/editar")
def edit(seller_id: int):
    seller = seller_model.get_seller(seller_id)
    if seller is None:
        abort(404)
    return render_template("sellers/form.html", seller=seller, next="")


@bp.post("/<int:seller_id>/editar")
def update(seller_id: int):
    seller = seller_model.get_seller(seller_id)
    if seller is None:
        abort(404)
    seller_model.update_seller(seller_id, request.form)
    flash("Vendedor actualizado correctamente.", "success")
    return redirect(url_for("sellers.index"))


@bp.post("/<int:seller_id>/eliminar")
def delete(seller_id: int):
    seller = seller_model.get_seller(seller_id)
    if seller is None:
        abort(404)
    seller_model.delete_seller(seller_id)
    flash(
        "Vendedor eliminado. Sus cotizaciones conservan los datos históricos.",
        "success",
    )
    return redirect(url_for("sellers.index"))


@bp.get("/api/<int:seller_id>")
def api_get(seller_id: int):
    seller = seller_model.get_seller(seller_id)
    if seller is None:
        return jsonify({"error": "not_found"}), 404
    return jsonify(
        {
            "id": seller["id"],
            "name": seller["name"],
            "role": seller["role"],
            "email": seller["email"],
            "phone": seller["phone"],
        }
    )
