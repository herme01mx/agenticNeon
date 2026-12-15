"""Memoria: cada tipo en su sitio, reglas de escritura y controles del usuario (embebedor falso, sin red)."""
import asyncio
import datetime as dt

from neon.memoria import Artefactos, Hechos, Memorias, Semantica, Sesion, contexto_inicial
from por_tema import Candidata, recordar_por_tema
from sesion import Asistente


def cand(tema, statement, conf=0.9, sens="low"):
    return Candidata(tema=tema, statement=statement, confidence=conf, sensitivity=sens, evidencia="...")


def test_cuatro_tipos_cuatro_sitios(tmp_path):
    m = Memorias()
    sesion = Sesion(objetivo="reembolso P-1002")                                     # muere con la sesión
    Hechos(m).escribir("C-1", "ultimo_pedido", "P-1002", fuente="ver_pedido")          # exacto, por clave
    Semantica(m).recordar("C-1", "Prefiere WhatsApp", 0.9, "ses-1")                   # por similitud
    ref = Artefactos(tmp_path).guardar("foto.jpg", b"\xff\xd8bytes")                 # por referencia
    assert sesion["objetivo"] and Hechos(m).leer("C-1", "ultimo_pedido") == "P-1002"
    assert Artefactos(tmp_path).leer(ref) == b"\xff\xd8bytes"
    assert all("foto" not in x.statement for x in Semantica(m).inspeccionar("C-1"))  # el fichero no es memoria


def test_reglas_de_escritura():
    sem = Semantica(Memorias())
    assert recordar_por_tema(sem, "C-1", cand("canal_contacto", "Prefiere WhatsApp", conf=0.5), "s1")[1] == "descartada"
    assert recordar_por_tema(sem, "C-1", cand("otro", "Tiene diabetes", sens="high"), "s1")[1] == "descartada"
    assert recordar_por_tema(sem, "C-1", cand("canal_contacto", "Prefiere WhatsApp"), "s1")[1] == "nueva"
    assert recordar_por_tema(sem, "C-1", cand("canal_contacto", "Prefiere WhatsApp"), "s2")[1] == "confirmada"
    m, = sem.inspeccionar("C-1")
    assert m.source_session_ids == ["s1", "s2"]                                       # procedencia
    assert recordar_por_tema(sem, "C-1", cand("canal_contacto", "Prefiere el correo"), "s3")[1] == "sustituida"
    assert [x.statement for x in sem.inspeccionar("C-1")] == ["[canal_contacto] Prefiere el correo"]


def test_caducidad_y_controles_del_usuario():
    hoy = dt.date(2026, 12, 15)
    sem = Semantica(Memorias(), hoy=hoy)
    mid, _ = sem.recordar("C-1", "Busca regalos de Navidad", 0.9, "s1", caduca_en_dias=20)
    sem.recordar("C-2", "Prefiere respuestas breves", 0.9, "s9")
    assert len(sem.buscar("C-1", "regalos")) == 1
    sem.hoy = dt.date(2027, 1, 10)
    assert sem.buscar("C-1", "regalos") == []                                          # caducó
    sem.hoy = hoy
    sem.corregir(mid, "Busca regalos de cumpleaños")
    assert sem.inspeccionar("C-1")[0].statement == "Busca regalos de cumpleaños"
    sem.olvidar(mid)
    assert sem.inspeccionar("C-1") == [] and len(sem.inspeccionar("C-2")) == 1         # solo lo suyo
    assert sem.olvidar_usuario("C-2") == 1


def test_contexto_inicial_acotado():
    m = Memorias()
    h, sem = Hechos(m), Semantica(m)
    h.escribir("C-1", "nombre", "Ana", fuente="crm")
    for i in range(50):
        sem.recordar("C-1", f"Preferencia número {i} sobre envíos rápidos", 0.9, "s1")
    ctx = contexto_inicial("C-1", "envíos rápidos", h, sem, k=3, max_caracteres=400)
    assert ctx.startswith("Hechos confirmados del cliente:\n- nombre: \"Ana\"") and len(ctx) <= 400


def test_la_extraccion_va_fuera_del_camino_critico():
    lento = []

    async def extraer_lento(user_id, texto, session_id):
        await asyncio.sleep(0.3)
        lento.append(session_id)

    async def escenario():
        a = Asistente(responder=lambda texto: "Respuesta.", extraer=extraer_lento)
        t0 = asyncio.get_running_loop().time()
        r = await a.turno("C-1", "Hola", "s1")
        latencia = asyncio.get_running_loop().time() - t0
        assert r == "Respuesta." and latencia < 0.1 and lento == []                   # el cliente no espera
        await a.cerrar()                                                               # fin de sesión: se vacía la cola
        assert lento == ["s1"]
    asyncio.run(escenario())


def test_corregir_por_codigo():
    from por_tema import Candidata, corregir_por_codigo
    msg = "Otra vez yo. Por favor contéstenme por WhatsApp. Ah, y tengo diabetes, por eso pedí el medidor."
    c = Candidata(tema="estilo_respuesta", statement="Tiene diabetes", confidence=0.0, sensitivity="low",
                  evidencia="tengo diabetes")
    r = corregir_por_codigo(c, msg)
    assert (r.confidence, r.sensitivity) == (0.9, "high")
    w = corregir_por_codigo(c.model_copy(update={"statement": "Prefiere WhatsApp", "evidencia": "contestenme por whatsapp"}), msg)
    assert (w.tema, w.confidence, w.sensitivity) == ("canal_contacto", 0.9, "low")
    inventada = corregir_por_codigo(c.model_copy(update={"statement": "Vive en Monterrey", "evidencia": "soy de Monterrey"}), msg)
    assert inventada.confidence == 0.3
    assert corregir_por_codigo(c.model_copy(update={"statement": " "}), msg) is None
