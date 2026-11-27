"""Pruebas funcionales del Cotizador (multiempresa, transporte y catálogo).

Ejecutar:
    python3 tests/test_features.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402


class TestConfig:
    SECRET_KEY = "cotizador-test"
    TESTING = True
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    DATE_FORMAT = "%d/%m/%Y"
    UPLOAD_SUBDIRS = ("branding", "items", "cache")


def main() -> None:
    workdir = tempfile.mkdtemp(prefix="cotizador_test_")
    try:
        TestConfig.DATABASE = os.path.join(workdir, "cotizador.db")
        TestConfig.UPLOAD_ROOT = os.path.join(workdir, "uploads")

        app = create_app(TestConfig)
        client = app.test_client()

        with app.app_context():
            from models import company as company_model
            from models import product as product_model
            from models import quote as quote_model

            default_company = company_model.get_company()
            assert default_company, "Debe existir una empresa predeterminada."
            second_id = company_model.create_company(
                {"name": "Empresa Dos S.A.S.", "nit": "NIT 2", "quote_prefix": "E2"}
            )
            product_id = product_model.create_product(
                {
                    "sku": "T-001",
                    "name": "Silla roja",
                    "description": "Silla de prueba",
                    "unit_price": 1000000,
                }
            )
            assert product_model.get_product(product_id)["name"] == "Silla roja"

        # Formulario con selector de empresa, catálogo y transporte.
        response = client.get("/cotizaciones/nueva")
        assert response.status_code == 200
        assert "Empresa que emite" in response.get_data(as_text=True)
        assert "products-data" in response.get_data(as_text=True)
        assert "Empresa Dos S.A.S." in response.get_data(as_text=True)

        payload = {
            "number": f"COT-{date.today().year}-0001",
            "issue_date": date.today().isoformat(),
            "valid_until": date.today().isoformat(),
            "company_id": str(second_id),
            "status": "borrador",
            "currency": "COP",
            "iva_rate": "19",
            "global_discount": "0",
            "client_name": "Cliente de prueba",
            "transport_included": "on",
            "transport_amount": "50000",
            "transport_note": "Flete de prueba",
            "seller_name": "Asesor de prueba",
            "item_name_1": "Silla roja",
            "item_description_1": "Silla de prueba",
            "item_price_1": "1000000",
            "item_qty_1": "1",
            "item_discount_1": "0",
            "item_product_id_1": str(product_id),
            "action": "save",
        }
        response = client.post("/cotizaciones/guardar", data=payload)
        assert response.status_code == 302, response.status_code

        with app.app_context():
            quote = quote_model.list_quotes()[0]
            assert quote["company_id"] == second_id
            assert quote["transport_included"] == 1
            assert abs(quote["transport_amount"] - 50000) < 0.01
            assert abs(quote["total"] - 1240000) < 0.01, quote["total"]
            detail = quote_model.get_quote(quote["id"])
            assert detail["items"][0]["product_id"] == product_id
            quote_id = quote["id"]

        # La empresa emisora aparece en la vista previa y el transporte se
        # muestra como concepto sin IVA con su nota en condiciones comerciales.
        response = client.get(f"/cotizaciones/{quote_id}")
        html = response.get_data(as_text=True)
        assert response.status_code == 200
        assert "Empresa Dos S.A.S." in html
        assert "Transporte (sin IVA)" in html
        assert "no incluido en la factura electrónica" in html
        assert html.find("IVA (") < html.find("Transporte (sin IVA)")
        # El estado es interno: no debe salir en el documento enviado al cliente.
        doc_html = html.split('<article class="doc">', 1)[-1]
        assert "· Borrador" not in doc_html
        assert ">Borrador<" not in doc_html

        # Exportaciones.
        response = client.get(f"/cotizaciones/{quote_id}/pdf")
        assert response.status_code == 200
        assert response.mimetype == "application/pdf"
        assert len(response.data) > 1000

        response = client.get(f"/cotizaciones/{quote_id}/word")
        assert response.status_code == 200
        assert response.mimetype == (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        assert len(response.data) > 1000

        # Catálogo y configuración multiempresa.
        assert client.get("/productos/").status_code == 200
        product_form = client.get("/productos/nuevo").get_data(as_text=True)
        assert "category-options" in product_form
        assert "iva-mode" not in product_form
        assert client.get("/configuracion/").status_code == 200

        response = client.post(
            "/configuracion/empresas/nueva",
            data={"name": "Empresa Tres"},
        )
        assert response.status_code == 302
        response = client.post(
            f"/configuracion/empresas/{second_id}/predeterminada"
        )
        assert response.status_code == 302
        with app.app_context():
            from models import company as company_model

            assert company_model.get_default_company_id() == second_id
            assert company_model.count_companies() == 3

        # Al eliminar la empresa de la cotización, la vista previa cae en la
        # empresa predeterminada sin romper el documento.
        response = client.post(f"/configuracion/empresas/{second_id}/eliminar")
        assert response.status_code == 302
        with app.app_context():
            from models import quote as quote_model

            assert quote_model.get_quote(quote_id)["company_id"] is None
        assert client.get(f"/cotizaciones/{quote_id}").status_code == 200

        print("Pruebas del Cotizador: todas las validaciones pasaron.")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
