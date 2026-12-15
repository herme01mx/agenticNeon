# Ejercicios — Módulo 10

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (2 pruebas).

## 1. La respuesta concuerda con las herramientas

La sección 10 pide comprobar el *"agreement between the real tool result and the final response"*. Escribe `discrepancias(pasos, respuesta) -> list[str]`. Cada identificador (`R-NNNN`, `P-NNNN`, `TRK-…`) y cada importe que aparezca en la respuesta tiene que haber salido de algún resultado o argumento de herramienta. Si no, es una discrepancia con un mensaje legible.

Cuidado con los formatos: el modelo escribe "$899.00", "899.00 MXN" o "1,200.00".

<details><summary>Solución</summary>

✅ [`concordancia.py`](proyecto-handson/soluciones/ejercicios/concordancia.py). Se juntan como texto todos los resultados y argumentos de las herramientas que fueron bien. Después se busca cada identificador e importe de la respuesta, con el importe normalizado (sin comas de miles).

```python
assert discrepancias(pasos, "Creamos el reembolso R-0003 de 1,200.00 para P-1002.") == \
    ["identificador R-0003 no sale de ninguna herramienta", "importe 1200.00 no sale de ninguna herramienta"]
```

Es la comprobación más rentable de este módulo: detecta el fallo más caro de un agente de soporte (prometer un reembolso con otro número u otro importe) sin ningún modelo. El módulo 13 la convierte en una **guardia de salida**: la respuesta mala no llega al cliente.
</details>

## 2. La misma petición, dos veces

El cliente de C02 no recibe respuesta y vuelve a escribir el mismo mensaje. Escribe una prueba que ejecute el grafo dos veces sobre la **misma** tienda y compruebe dos cosas:

- hay un solo reembolso;
- la segunda respuesta explica por qué no hay otro.

<details><summary>Solución</summary>

✅ [`test_ejercicios.py`](proyecto-handson/soluciones/ejercicios/test_ejercicios.py), `test_2_la_misma_peticion_dos_veces_no_reembolsa_dos_veces`. La segunda vez, `comprobar_elegibilidad` devuelve `ya_reembolsado`, porque el máximo reembolsable ya es 0, y el grafo rechaza.

Fíjate en **qué** lo impide. No es la clave de idempotencia: el grafo genera una clave nueva en cada ejecución. Es la política, que descuenta lo ya reembolsado. Son dos defensas distintas:

- **Idempotencia**: el *mismo intento* repetido (un reintento de red) no duplica.
- **Política**: un *intento nuevo* por lo mismo no supera el máximo.

Hacen falta las dos. Una prueba de evaluación que cubra solo una deja la otra sin vigilar.
</details>

## 3. (Abierto) Un caso nuevo por cada fallo

Elige un fallo que hayas visto en los módulos anteriores, por ejemplo el traspaso inválido del módulo 7 o la habilidad que no se activó en el módulo 8. Escríbelo como caso en el formato de `casos.json`: `mensaje`, `esperado.accion`, `debe_llamar`, `no_debe_llamar` y `menciona`. Ejecútalo con `python evaluar.py grafo --k 3 <ID>`.

Así crece una suite útil: cada incidente de producción se convierte en un caso, y el caso queda para siempre. No hay solución única. Comprueba al menos que `comprobar_resultado` y `comprobar_trayectoria` dan fallos legibles cuando el sistema lo hace mal.
