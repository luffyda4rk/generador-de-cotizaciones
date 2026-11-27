"""Carga datos de ejemplo para probar el cotizador.

Ejemplo:
    python3 scripts/ejemplo_prueba.py
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from models import client as client_model
from models import company as company_model
from models import product as product_model
from models import quote as quote_model
from models import seller as seller_model
from services import calc


def seed() -> None:
    app = create_app()
    with app.app_context():
        company = company_model.get_company()

        if company_model.count_companies() <= 1:
            company_model.create_company(
                {
                    "name": "Comercializadora Andina S.A.S.",
                    "nit": "NIT 901.555.222-1",
                    "address": "Carrera 43A # 18-95",
                    "city": "Medellín, Colombia",
                    "phone": "+57 604 555 0202",
                    "email": "comercial@andina-ejemplo.co",
                    "website": "www.andina-ejemplo.co",
                    "primary_color": "#1F5F4A",
                    "accent_color": "#D9A441",
                    "default_terms": (
                        "1. Precios sujetos a cambios sin previo aviso.\n"
                        "2. Documento informativo hasta la aprobación escrita."
                    ),
                }
            )

        catalog = [
            {
                "sku": "SRV-CLOUD-01",
                "name": "Servidor Cloud x1",
                "description": "Quad core, 16 GB RAM, 2 TB SSD NVMe, SSH 24/7.",
                "category": "Infraestructura",
                "unit_price": 850000,
                "iva_mode": "auto",
            },
            {
                "sku": "BKP-365",
                "name": "Backup365",
                "description": "Cifrado end-to-end, rotación diaria de copias.",
                "category": "Licencias",
                "unit_price": 35500,
                "iva_mode": "auto",
            },
            {
                "sku": "LIC-WEB-12",
                "name": "Licencia Web x1",
                "description": "Acceso ilimitado a plataforma por 12 meses.",
                "category": "Licencias",
                "unit_price": 1200000,
                "iva_mode": "manual",
                "iva_rate": 5,
            },
        ]
        for sample in catalog:
            product_model.create_product(sample)

        client_juridico = client_model.create_client(
            {
                "name": "Empresa de Prueba S.A.S.",
                "doc_type": "NIT",
                "doc_number": "000.000.000-0",
                "client_type": "juridica",
                "contact": "Dirección de Ventas",
                "email": "ventas@empresa-prueba.co",
                "phone": "+57 601 555 0101",
                "address": "Calle 100 # 20-05",
                "city": "Bogotá D.C., Colombia",
            }
        )
        client_natural = client_model.create_client(
            {
                "name": "María Pérez",
                "doc_type": "Cédula",
                "doc_number": "123.456.789",
                "client_type": "natural",
                "contact": "María Pérez",
                "email": "maria.perez@ejemplo.co",
                "phone": "+57 321 555 1122",
                "address": "Calle 34 # 15-22",
                "city": "Medellín, Colombia",
            }
        )
        seller = seller_model.create_seller(
            {
                "name": "Andrés Castro",
                "role": "Asesor de ventas",
                "email": "acastro@empresa.co",
                "phone": "+57 316 555 2244",
            }
        )

        today = date.today()
        items = [
            {
                "name": "Servidor Cloud x1",
                "description": "Quad core, 16 GB RAM, 2 TB SSD NVMe, SSH 24/7.",
                "target_type": "cliente",
                "target_name": "",
                "unit_price": 850000,
                "quantity": 1,
                "discount_pct": 5,
                "iva_mode": "auto",
                "iva_rate": None,
                "image_path": None,
            },
            {
                "name": "Backup365 x2",
                "description": "Cifrado end-to-end, rotación diaria de copias.",
                "target_type": "cliente",
                "target_name": "",
                "unit_price": 35500,
                "quantity": 2,
                "discount_pct": 0,
                "iva_mode": "auto",
                "iva_rate": None,
                "image_path": None,
            },
            {
                "name": "Licencia Web x1",
                "description": "Acceso ilimitado a plataforma por 12 meses.",
                "target_type": "cliente",
                "target_name": "",
                "unit_price": 1200000,
                "quantity": 1,
                "discount_pct": 10,
                "iva_mode": "manual",
                "iva_rate": 5,
                "image_path": None,
            },
        ]

        enriched, totals = calc.compute(items, 7, 19, transport=45000)
        for item in enriched:
            item["iva_rate"] = item.get("iva_rate_effective")

        number, counter = quote_model.generate_number(
            company.get("quote_prefix") or "COT", company_id=company.get("id")
        )
        quote = quote_model.create_quote(
            {
                "number": number,
                "issue_date": today.isoformat(),
                "valid_until": (today + timedelta(days=15)).isoformat(),
                "company_id": company.get("id"),
                "client_id": client_juridico,
                "seller_id": seller,
                "client_type": "juridica",
                "client_name": "Empresa de Prueba S.A.S.",
                "client_doc": "NIT 000.000.000-0",
                "client_contact": "Dirección de Ventas",
                "client_email": "ventas@empresa-prueba.co",
                "client_phone": "+57 601 555 0101",
                "client_address": "Calle 100 # 20-05",
                "client_city": "Bogotá D.C., Colombia",
                "seller_name": "Andrés Castro",
                "seller_role": "Asesor de ventas",
                "seller_email": "acastro@empresa.co",
                "seller_phone": "+57 316 555 2244",
                "location": "Bogotá D.C.",
                "currency": company.get("currency") or "COP",
                "iva_rate": 19,
                "global_discount": 7,
                "transport_included": 1,
                "transport_amount": 45000,
                "transport_note": "Flete a Bogotá D.C.",
                "notes": "Datos de ejemplo: cotización con IVA mixto, descuentos y transporte exento.",
                "terms": (
                    "1. Los precios expresados en la moneda señalada pueden sufrir cambios.\n"
                    "2. Esta cotización es documento informativo hasta su aprobación.\n"
                    "3. Los precios no incluyen impuestos internos al exterior."
                ),
                "payment_terms": "",
                "delivery_time": "5 a 10 días hábiles",
                "subtotal": totals["subtotal"],
                "item_discounts": totals["item_discounts"],
                "global_discount_amount": totals["global_discount_amount"],
                "taxable_base": totals["taxable_base"],
                "iva_total": totals["iva_total"],
                "total": totals["total"],
                "status": "enviada",
            },
            enriched,
        )
        quote_model.bump_counter(counter + 1, company.get("id"))

        print("clientes de prueba:")
        print(f"  1. {client_model.get_client(client_juridico)['name']} (jurídica)")
        print(f"  2. {client_model.get_client(client_natural)['name']} (persona natural)")
        print(f"vendedor de prueba: Andrés Castro")
        print(f"cotización de prueba: {number}")
        print(f"total aproximado: {totals['total']:,.2f} COP")


if __name__ == "__main__":
    seed()
