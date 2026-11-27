"""Cálculos de la cotización (precios, descuentos, IVA y totales).

Toda la aritmética monetaria se realiza con ``Decimal`` para evitar errores
de redondeo propios de los números de punto flotante.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

TWO_PLACES = Decimal("0.01")


def to_decimal(value: Any, default: str = "0") -> Decimal:
    """Convierte valores de formulario a Decimal de forma tolerante."""
    if value is None or value == "":
        return Decimal(default)
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    text = str(value).strip().replace(" ", "")
    # Formato local: 1.234,56 -> 1234.56
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return Decimal(default)


def q2(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def compute(
    items: list[dict[str, Any]],
    global_discount: Any = 0,
    default_iva: Any = 19,
    transport: Any = 0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Calcula los valores de cada ítem y los totales de la cotización.

    Reglas:
    * Valor bruto = precio unitario x cantidad.
    * Descuento de línea = valor bruto x % descuento.
    * Subtotal de línea = valor bruto - descuento.
    * IVA de línea = subtotal de línea x tarifa (global o manual).
    * El descuento global se aplica proporcionalmente sobre las bases y el
      IVA se recalcula usando la tarifa efectiva ponderada.
    * El transporte es un valor adicional exento de IVA: no entra en la base
      gravable ni recibe descuento global.
    """
    gd = to_decimal(global_discount)
    base_iva = to_decimal(default_iva, "19")

    enriched: list[dict[str, Any]] = []
    gross_total = Decimal("0")
    item_discounts = Decimal("0")
    base_total = Decimal("0")
    weighted_iva = Decimal("0")
    rates_used: set[Decimal] = set()

    for item in items:
        price = max(to_decimal(item.get("unit_price")), Decimal("0"))
        quantity = max(to_decimal(item.get("quantity"), "1"), Decimal("0"))
        discount_pct = min(max(to_decimal(item.get("discount_pct")), Decimal("0")), Decimal("100"))

        if item.get("iva_mode") == "manual":
            rate = max(to_decimal(item.get("iva_rate"), str(base_iva)), Decimal("0"))
        else:
            rate = max(base_iva, Decimal("0"))

        gross = price * quantity
        line_discount = gross * discount_pct / Decimal("100")
        line_base = gross - line_discount
        line_iva = line_base * rate / Decimal("100")

        gross_total += gross
        item_discounts += line_discount
        base_total += line_base
        weighted_iva += line_base * rate
        rates_used.add(rate)

        enriched.append(
            {
                **item,
                "iva_rate_effective": float(rate),
                "line_gross": float(q2(gross)),
                "line_discount": float(q2(line_discount)),
                "line_subtotal": float(q2(line_base)),
                "line_iva": float(q2(line_iva)),
                "line_total": float(q2(line_base + line_iva)),
            }
        )

    global_discount_amount = base_total * gd / Decimal("100")
    taxable_base = base_total - global_discount_amount
    effective_rate = (weighted_iva / base_total) if base_total else base_iva
    iva_total = taxable_base * effective_rate / Decimal("100")
    transport_amount = max(to_decimal(transport), Decimal("0"))
    total = taxable_base + iva_total + transport_amount

    totals = {
        "gross": float(q2(gross_total)),
        "item_discounts": float(q2(item_discounts)),
        "subtotal": float(q2(base_total)),
        "global_discount_pct": float(q2(gd)),
        "global_discount_amount": float(q2(global_discount_amount)),
        "taxable_base": float(q2(taxable_base)),
        "iva_rate": float(q2(effective_rate)),
        "iva_total": float(q2(iva_total)),
        "transport": float(q2(transport_amount)),
        "total": float(q2(total)),
        "uniform_rate": len(rates_used) <= 1,
        "has_item_discounts": item_discounts > 0,
        "has_global_discount": global_discount_amount > 0,
        "has_transport": transport_amount > 0,
    }
    return enriched, totals
