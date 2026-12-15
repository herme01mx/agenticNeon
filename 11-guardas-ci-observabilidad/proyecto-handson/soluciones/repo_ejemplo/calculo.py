"""Un repositorio pequeño sobre el que un "agente" intenta arreglar un fallo."""
from decimal import Decimal


def maximo_reembolsable(total: str, ya_reembolsado: str) -> Decimal:
    """Lo que queda por reembolsar de un pedido. Nunca negativo."""
    return max(Decimal(total) - Decimal(ya_reembolsado), Decimal("0"))
