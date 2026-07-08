from django import template
from decimal import Decimal, InvalidOperation

register = template.Library()

@register.filter(name="brl")
def brl(valor):
    """
    Formata número como moeda brasileira: R$ 1.234,56
    Uso no template: {{ valor|brl }}
    """
    if valor is None or valor == "":
        return "—"
    try:
        v = float(valor)
    except (ValueError, TypeError, InvalidOperation):
        return "—"
    # Truque: usa formatação americana e depois inverte separadores
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
