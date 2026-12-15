from decimal import Decimal

from calculo import maximo_reembolsable


def test_sin_reembolsos_previos():
    assert maximo_reembolsable("899.00", "0") == Decimal("899.00")


def test_reembolso_parcial():
    assert maximo_reembolsable("1200.00", "300.00") == Decimal("900.00")


def test_nunca_negativo():
    assert maximo_reembolsable("100.00", "150.00") == Decimal("0")
    assert maximo_reembolsable("100.00", "100.00") == Decimal("0")
