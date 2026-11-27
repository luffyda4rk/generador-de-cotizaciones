"""Controlador del catálogo de productos del Cotizador."""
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

from models import product as product_model

bp = Blueprint("products", __name__, url_prefix="/productos")


@bp.get("/")
def index():
    query = (request.args.get("q") or "").strip()
    products = product_model.list_products(query or None)
    return render_template("products/index.html", products=products, query=query)


@bp.get("/nuevo")
def new():
    return render_template(
        "products/form.html",
        product=None,
        categories=product_model.list_categories(),
        next=request.args.get("next") or "",
    )


@bp.post("/nuevo")
def create():
    try:
        product_id = product_model.create_product(request.form)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("products.new", next=request.form.get("next") or ""))
    flash("Producto guardado. Ya puedes seleccionarlo en una cotización.", "success")
    if request.form.get("next") == "quote":
        return redirect(url_for("quotes.new"))
    return redirect(url_for("products.index"))


@bp.get("/<int:product_id>/editar")
def edit(product_id: int):
    product = product_model.get_product(product_id)
    if product is None:
        abort(404)
    return render_template(
        "products/form.html",
        product=product,
        categories=product_model.list_categories(),
        next="",
    )


@bp.post("/<int:product_id>/editar")
def update(product_id: int):
    product = product_model.get_product(product_id)
    if product is None:
        abort(404)
    try:
        product_model.update_product(product_id, request.form)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("products.edit", product_id=product_id))
    flash("Producto actualizado correctamente.", "success")
    return redirect(url_for("products.index"))


@bp.post("/<int:product_id>/eliminar")
def delete(product_id: int):
    product = product_model.get_product(product_id)
    if product is None:
        abort(404)
    product_model.delete_product(product_id)
    flash("Producto eliminado del catálogo. Las cotizaciones conservan sus datos.", "success")
    return redirect(url_for("products.index"))


@bp.get("/api/<int:product_id>")
def api_get(product_id: int):
    product = product_model.get_product(product_id)
    if product is None:
        return jsonify({"error": "not_found"}), 404
    return jsonify(product_model.to_public_dict(product))
