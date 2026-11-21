"""Controlador de clientes."""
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

from models import client as client_model

bp = Blueprint("clients", __name__, url_prefix="/clientes")


@bp.get("/")
def index():
    query = (request.args.get("q") or "").strip()
    clients = client_model.list_clients(query or None)
    return render_template("clients/index.html", clients=clients, query=query)


@bp.get("/nuevo")
def new():
    return render_template(
        "clients/form.html",
        client=None,
        next=request.args.get("next") or "",
    )


@bp.post("/nuevo")
def create():
    client_id = client_model.create_client(request.form)
    flash("Cliente creado correctamente.", "success")
    if request.form.get("next") == "quote":
        return redirect(url_for("quotes.new", cliente=client_id))
    return redirect(url_for("clients.index"))


@bp.get("/<int:client_id>/editar")
def edit(client_id: int):
    client = client_model.get_client(client_id)
    if client is None:
        abort(404)
    return render_template("clients/form.html", client=client, next="")


@bp.post("/<int:client_id>/editar")
def update(client_id: int):
    client = client_model.get_client(client_id)
    if client is None:
        abort(404)
    client_model.update_client(client_id, request.form)
    flash("Cliente actualizado correctamente.", "success")
    return redirect(url_for("clients.index"))


@bp.post("/<int:client_id>/eliminar")
def delete(client_id: int):
    client = client_model.get_client(client_id)
    if client is None:
        abort(404)
    client_model.delete_client(client_id)
    flash("Cliente eliminado. Sus cotizaciones conservan los datos históricos.", "success")
    return redirect(url_for("clients.index"))


@bp.get("/api/<int:client_id>")
def api_get(client_id: int):
    client = client_model.get_client(client_id)
    if client is None:
        return jsonify({"error": "not_found"}), 404
    return jsonify(
        {
            "id": client["id"],
            "name": client["name"],
            "doc": client_model.client_document(client),
            "client_type": client.get("client_type") or "juridica",
            "contact": client["contact"],
            "email": client["email"],
            "phone": client["phone"],
            "address": client["address"],
            "city": client["city"],
        }
    )
