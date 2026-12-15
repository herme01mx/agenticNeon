"""Uso: python validar_reembolso.py IMPORTE MAXIMO  -> sale con 0 si el importe es válido."""
import sys
from decimal import Decimal

importe, maximo = (Decimal(x) for x in sys.argv[1:3])
ok = Decimal("0") < importe <= maximo
print("válido" if ok else f"inválido: {importe} no está entre 0 y {maximo}")
sys.exit(0 if ok else 1)
