"""Base sintética para un RCT de oferta de aumento de línea de tarjeta de crédito.

Datos SINTÉTICOS calibrados con evidencia pública (Banxico, Indicadores básicos de tarjetas
de crédito jun-2025; Castellanos et al., NBER w24849; perfiles individuales ENIF 2024).
No son clientes reales.
Metodología: simulacion/README.md.

Uso (desde la raíz del proyecto):
    python simulacion/generar_base_tarjetas.py <ruta a enif_2024_bd_csv.zip> [carpeta de salida]

Escribe en la carpeta de salida (por omisión simulacion/salidas/):
    tarjetas_verdad.csv.gz     resultados potenciales con y sin oferta (la "verdad")
    calibracion_tarjetas.json  configuración, controles de calibración y huella de la ENIF
"""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

SALIDA = Path(__file__).resolve().parent / "salidas"
REPORTE = SALIDA / "calibracion_tarjetas.json"
ENIF = None  # se fija en __main__ con la ruta que da el usuario

COLS_ENIF = ["llave_enif", "sexo", "edad", "escolaridad", "estado_conyugal", "condicion_actividad",
             "posicion_ocupacion", "ingreso_imputado", "ingreso_bajo_piso", "ingreso_variable", "formal", "indigena",
             "region", "tam_localidad", "smartphone", "cuenta_nomina", "cuenta_ahorro",
             "cuenta_app_no_bancaria", "usa_app_banco", "tarjeta_departamental", "credito_nomina",
             "credito_personal", "credito_automotriz", "credito_vivienda", "credito_app",
             "atraso_tarjeta_desde_jun23", "usos_tarjeta_mes", "rechazo_credito_previo",
             "credito_ante_sobregasto"]
SINTETICAS = ["nomina_en_banco", "tarjetas_otros_bancos", "productos_banco", "consultas_buro_6m",
              "pct_saldo_promociones"]
ESTRATOS_ANT = ["6-11", "12-23", "24+"]
TIPOS_PAGO = ["totalero", "revolvente", "minimo"]

CONFIG = {
    "semilla": 20261123,
    "n_tarjetas": 300_000,
    # Banxico RIB tarjetas jun-2025, banco de referencia (Cuadros 4, 7, 8, 9 y 10)
    "mezcla_tipo": {"Clasica": 251, "Oro": 2_928, "Platino": 255},  # miles de tarjetas
    "limite_medio_tipo": {"Clasica": 62_000, "Oro": 64_000, "Platino": 199_000},
    "saldo_medio_objetivo": 92_583e6 / 3_435e3,  # saldo total / tarjetas
    "no_totaleros_tarjetas": 0.314,
    "no_totaleros_saldo": 0.583,
    "tasa_efectiva_no_totaleros": 0.373,
    # Sistema jun-2025: de los no totaleros que pagaron al menos el mínimo, 25.5% pagó el mínimo
    "minimo_entre_no_totaleros": 0.255,
    "elasticidad_limite_ingreso": 0.5,  # supuesto
    "ruido_limite_sd": 0.30,  # supuesto
    # Antigüedad (supuesto) y elegibilidad
    "antiguedad_prob": {"<6": 0.08, "6-11": 0.10, "12-23": 0.15, "24+": 0.67},
    "aumento_reciente_prob": 0.15,  # supuesto: aumento en los últimos 6 meses
    # Tratamiento: oferta de aumento
    "aumento_pct": 0.25,  # supuesto
    "aceptacion": {"totalero": 0.40, "revolvente": 0.65, "minimo": 0.75},  # supuesto
    # Respuesta de deuda a 12 meses por cada peso de aumento: anclada en Castellanos et al.
    # (69 centavos en 6-11 meses/mínimo; 3 en 24+/totalero; 32 promedio); resto interpolado
    "respuesta_deuda": {
        "minimo": {"6-11": 0.69, "12-23": 0.55, "24+": 0.40},
        "revolvente": {"6-11": 0.35, "12-23": 0.25, "24+": 0.15},
        "totalero": {"6-11": 0.10, "12-23": 0.06, "24+": 0.03},
    },
    "respuesta_sd": 0.5,  # dispersión multiplicativa (log) entre clientes
    # Riesgo de incumplimiento a 12 meses (log-momios; supuestos)
    "incumplimiento_12m_control_elegibles": 0.04,  # supuesto; IMOR tarjetas sistema 3.3% (saldo)
    # "minimo" bajó de 0.8 a 0.4 el 23-11-2026 (opción A) para no contar dos veces el riesgo
    # que ya entra por atraso previo, informalidad e ingreso variable
    "riesgo": {"uso": 2.0, "carga": 0.5, "minimo": 0.4, "revolvente": 0.4,
               "ln_ingreso": -0.4, "antiguedad_6_11": 0.4, "u_sd": 1.0, "choque_prob": 0.08,
               "choque_efecto": 1.2,
               # agregados con las variables individuales de la ENIF (supuestos)
               "atraso_previo": 0.7, "informal": 0.3, "ingreso_variable": 0.2,
               "nomina_en_banco": -0.3, "consultas_buro": 0.15},
    # Piso de ingreso: ≈1 salario mínimo mensual 2024 (248.93 × 30.4; valor no verificado aquí).
    # Supuesto de ingreso mínimo para tener tarjeta; el ingreso ENIF es autodeclarado y laboral.
    "ingreso_minimo_mensual": 7_500,
    "nomina_mismo_banco": 0.5,  # supuesto: fracción de cuentas de nómina en el mismo banco
    "tarjetas_otros_media": 0.6,  # supuesto
    "disposicion_al_incumplir": 0.5,  # fracción de la línea disponible que se usa antes de incumplir
    "severidad": 0.80,  # supuesto
    "costo_fondeo": 0.08,  # supuesto anual
    "horizonte_meses": 12,
}


def logistica(x):
    return 1 / (1 + np.exp(-x))


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


PERIODO_MENSUAL = {1: 52 / 12, 2: 2.0, 3: 1.0, 4: 1 / 12}  # P3_11B: semana, quincena, mes, año
NIVEL = {0: "ninguno", 1: "basica", 2: "basica", 3: "basica", 4: "basica", 5: "media_tecnica",
         6: "media_superior", 7: "media_tecnica", 8: "licenciatura", 9: "posgrado", 10: "posgrado",
         11: "posgrado"}
CONYUGAL = {1: "union_libre", 2: "separado", 3: "divorciado", 4: "viudo", 5: "casado", 6: "soltero"}
ACTIVIDAD = {1: "trabaja", 2: "trabaja", 3: "busca_trabajo", 4: "busca_trabajo", 5: "jubilado",
             6: "estudiante", 7: "hogar", 8: "limitacion", 9: "otra"}
POSICION = {1: "empleado", 2: "jornalero", 3: "ayudante", 4: "empleador", 5: "cuenta_propia",
            6: "sin_pago"}
REGION = {1: "noroeste", 2: "noreste", 3: "occidente_bajio", 4: "cdmx", 5: "centro_sur_oriente", 6: "sur"}


def perfiles_enif(rng):
    """Personas elegidas de la ENIF 2024 con tarjeta de crédito bancaria (P6_2_2 = 1)."""
    with zipfile.ZipFile(ENIF) as z, z.open("TMODULO.csv") as h:
        m = pd.read_csv(h, encoding="latin-1", low_memory=False)
    m = m[m["P6_2_2"] == 1].reset_index(drop=True)
    si = lambda c: (m[c] == 1).astype(int)  # noqa: E731
    p = pd.DataFrame({
        "llave_enif": m["LLAVEMOD"], "factor": m["FAC_PER"],
        "sexo": np.where(m["SEXO"] == 2, "mujer", "hombre"), "edad": m["EDAD_V"],
        "escolaridad": m["NIV"].map(NIVEL).fillna("no_sabe"),
        "estado_conyugal": m["P3_2"].map(CONYUGAL),
        "condicion_actividad": m["P3_8"].map(ACTIVIDAD),
        "posicion_ocupacion": m["P3_10"].map(POSICION).fillna("no_aplica"),
        "ingreso_variable": (m["P3_12"] == 2).astype(int),
        "formal": m["P3_13"].isin([1, 2, 3, 4]).astype(int),
        "indigena": si("P3_6"), "region": m["REGION"].map(REGION), "tam_localidad": m["TLOC"],
        "smartphone": si("P3_14"), "cuenta_nomina": si("P5_4_1"), "cuenta_ahorro": si("P5_4_4"),
        "cuenta_app_no_bancaria": si("P5_4_8"), "usa_app_banco": (m["P5_17_2"] == 1).astype(int),
        "tarjeta_departamental": si("P6_2_1"), "credito_nomina": si("P6_2_3"),
        "credito_personal": si("P6_2_4"), "credito_automotriz": si("P6_2_5"),
        "credito_vivienda": si("P6_2_6"), "credito_app": si("P6_2_8"),
        "atraso_tarjeta_desde_jun23": (m["P6_3_2"] == 1).astype(int),
        "usos_tarjeta_mes": m["P6_8"].replace({88: 0.5, 99: np.nan}),
        "rechazo_credito_previo": si("P6_16"),
        "credito_ante_sobregasto": (m["P4_4_6"] == 1).astype(int),
    })
    # Ingreso por trabajo mensual (P3_11A × periodicidad); 0 = sin ingreso, 99888 = no responde
    monto = m["P3_11A"].where(~m["P3_11A"].isin([0, 99888]))
    p["ingreso_mensual"] = monto * m["P3_11B"].map(PERIODO_MENSUAL)
    p["ingreso_imputado"] = p["ingreso_mensual"].isna().astype(int)
    # Imputación hot-deck dentro de escolaridad × grupo de edad (sin ingreso laboral o sin respuesta)
    p["_g"] = p["escolaridad"] + "|" + pd.cut(p["edad"], [0, 29, 44, 59, 200]).astype(str)
    for g, idx in p[p["ingreso_imputado"] == 1].groupby("_g").groups.items():
        donantes = p.loc[(p["_g"] == g) & (p["ingreso_imputado"] == 0), "ingreso_mensual"].to_numpy()
        if len(donantes) == 0:
            donantes = p.loc[p["ingreso_imputado"] == 0, "ingreso_mensual"].to_numpy()
        p.loc[idx, "ingreso_mensual"] = rng.choice(donantes, size=len(idx))
    p["ingreso_bajo_piso"] = (p["ingreso_mensual"] < CONFIG["ingreso_minimo_mensual"]).astype(int)
    p["ingreso_mensual"] = p["ingreso_mensual"].clip(lower=CONFIG["ingreso_minimo_mensual"])
    return p.drop(columns="_g")


def biseccion(f, lo, hi, it=40):
    flo = f(lo)
    for _ in range(it):
        m = 0.5 * (lo + hi)
        fm = f(m)
        if (fm > 0) == (flo > 0):
            lo, flo = m, fm
        else:
            hi = m
    return 0.5 * (lo + hi)


def generar(cfg=CONFIG):
    rng = np.random.default_rng(cfg["semilla"])
    n = cfg["n_tarjetas"]
    p = perfiles_enif(rng)

    # 1. Cartera: personas ENIF con tarjeta bancaria, ponderadas por FAC_PER
    idx = rng.choice(len(p), size=n, p=p["factor"] / p["factor"].sum())
    d = pd.DataFrame({"id_tarjeta": np.arange(1, n + 1)})
    for c in COLS_ENIF:
        d[c] = p[c].to_numpy()[idx]
    d["edad"] = np.clip(d["edad"] + rng.integers(-2, 3, n), 18, 90)
    d["ingreso_mensual"] = p["ingreso_mensual"].to_numpy()[idx] * np.exp(0.1 * rng.standard_normal(n) - 0.005)

    # Variables bancarias sintéticas (supuestos; ninguna encuesta las mide)
    d["nomina_en_banco"] = (d["cuenta_nomina"].astype(bool) & (rng.random(n) < cfg["nomina_mismo_banco"])).astype(int)
    d["tarjetas_otros_bancos"] = rng.poisson(cfg["tarjetas_otros_media"], n).clip(0, 5)
    d["productos_banco"] = 1 + d["nomina_en_banco"] + rng.binomial(1, 0.35, n) + rng.binomial(1, 0.15, n)
    d["consultas_buro_6m"] = rng.poisson(0.6 + 0.8 * d["rechazo_credito_previo"] + 0.4 * (d["credito_app"]), n)
    d["pct_saldo_promociones"] = rng.beta(2, 2, n)

    # Tipo de tarjeta por rango de ingreso (Clásica abajo, Platino arriba), mezcla del banco de referencia
    mez = pd.Series(cfg["mezcla_tipo"], dtype=float)
    mez = mez / mez.sum()
    rango = d["ingreso_mensual"].rank(pct=True, method="first").to_numpy()
    cortes = np.cumsum(mez.to_numpy())
    d["tipo_tarjeta"] = np.array(mez.index)[np.searchsorted(cortes, rango, side="left").clip(0, 2)]

    # Límite: media por tipo del banco de referencia, elasticidad al ingreso dentro de tipo
    lim = np.empty(n)
    for t, media in cfg["limite_medio_tipo"].items():
        m = d["tipo_tarjeta"].to_numpy() == t
        y = d.loc[m, "ingreso_mensual"].to_numpy()
        base = (y / np.median(y)) ** cfg["elasticidad_limite_ingreso"] * np.exp(
            cfg["ruido_limite_sd"] * rng.standard_normal(m.sum()))
        lim[m] = media * base / base.mean()
    d["limite"] = np.round(lim, -2)

    # Antigüedad y elegibilidad
    ant = pd.Series(cfg["antiguedad_prob"])
    d["antiguedad"] = rng.choice(ant.index.to_numpy(), size=n, p=ant.to_numpy())
    d["aumento_reciente"] = (rng.random(n) < cfg["aumento_reciente_prob"]).astype(int)

    # 2. Comportamiento de pago (previo): no totalero más probable con menor ingreso
    ln_y = np.log(d["ingreso_mensual"] / 15_000)
    # Índice de restricción de liquidez observable (supuesto): ingreso, formalidad, atrasos previos
    restr = (-0.5 * ln_y + 0.6 * d["atraso_tarjeta_desde_jun23"] + 0.3 * (1 - d["formal"])
             + 0.2 * d["ingreso_variable"] + 0.3 * d["credito_ante_sobregasto"]).to_numpy()
    z_nt = rng.standard_normal(n) + restr
    a_nt = biseccion(lambda a: logistica(a + z_nt).mean() - cfg["no_totaleros_tarjetas"], -6, 6)
    no_tot = rng.random(n) < logistica(a_nt + z_nt)
    z_min = rng.standard_normal(n) + restr
    a_min = biseccion(lambda a: logistica(a + z_min[no_tot]).mean() - cfg["minimo_entre_no_totaleros"], -6, 6)
    minimo = no_tot & (rng.random(n) < logistica(a_min + z_min))
    # 5% de no totaleros no cubre el mínimo (sistema): atraso, no elegible
    atraso = no_tot & ~minimo & (rng.random(n) < 0.05 / (1 - cfg["minimo_entre_no_totaleros"]))
    d["tipo_pago"] = np.where(minimo, "minimo", np.where(no_tot, "revolvente", "totalero"))
    d["atraso_6m"] = atraso.astype(int)

    # Uso de la línea (saldo / límite): betas con escala calibrada a saldo medio y participación
    b_t = rng.beta(2, 8, n)
    b_r = rng.beta(4, 4, n)
    b_m = rng.beta(6, 3, n)
    nt = d["tipo_pago"].to_numpy() != "totalero"
    es_min = d["tipo_pago"].to_numpy() == "minimo"

    def saldo(st, sr):
        u = np.where(nt, np.minimum(np.where(es_min, b_m, b_r) * sr, 0.98), np.minimum(b_t * st, 0.98))
        return u * d["limite"].to_numpy()

    def f_part(sr):
        st = biseccion(lambda st: saldo(st, sr).mean() - cfg["saldo_medio_objetivo"], 0.01, 5)
        s = saldo(st, sr)
        return s[nt].sum() / s.sum() - cfg["no_totaleros_saldo"], st
    sr = biseccion(lambda sr: f_part(sr)[0], 0.05, 2.0)
    st = f_part(sr)[1]
    d["saldo_previo"] = saldo(st, sr)
    d["uso_previo"] = d["saldo_previo"] / d["limite"]
    d["carga_previa"] = d["saldo_previo"] / d["ingreso_mensual"]
    r = cfg["riesgo"]
    u = rng.standard_normal(n)
    eps = rng.standard_normal(n)
    d["score_buro"] = np.clip(np.round(680 - 60 * (np.sqrt(0.5) * u + np.sqrt(0.5) * eps)), 400, 850).astype(int)

    # 3. Asignación interna de la versión anterior. Se DESCARTA (no se guarda en las
    #    salidas); se conserva solo porque consume números aleatorios y quitarla cambiaría
    #    toda la base. La asignación del experimento la hace el analista (scripts/03).
    eleg = (d["antiguedad"] != "<6") & (d["aumento_reciente"] == 0) & (d["atraso_6m"] == 0)
    d["elegible"] = eleg.astype(int)
    d["estrato"] = np.where(eleg, d["antiguedad"] + "|" + d["tipo_pago"], "")
    d["grupo"] = ""
    for e in d.loc[eleg, "estrato"].unique():
        ids = d.index[d["estrato"] == e].to_numpy()
        ids = rng.permutation(ids)
        mitad = len(ids) // 2
        d.loc[ids[:mitad], "grupo"] = "oferta"
        d.loc[ids[mitad:], "grupo"] = "control"

    # 4. Resultados potenciales a 12 meses (sorteos comunes para ambos estados)
    acep_p = d["tipo_pago"].map(cfg["aceptacion"]).to_numpy()
    acepta = rng.random(n) < acep_p
    resp = np.array([cfg["respuesta_deuda"][tp].get(a, 0.0) for tp, a in zip(d["tipo_pago"], d["antiguedad"])])
    resp = resp * np.exp(cfg["respuesta_sd"] * rng.standard_normal(n) - cfg["respuesta_sd"] ** 2 / 2)
    choque = rng.random(n) < r["choque_prob"]
    u_inc = rng.random(n)
    mes_inc = rng.integers(1, cfg["horizonte_meses"] + 1, n)

    L0 = d["limite"].to_numpy()
    D0 = d["saldo_previo"].to_numpy()
    y = d["ingreso_mensual"].to_numpy()

    def estado(aumenta):
        L = L0 * (1 + cfg["aumento_pct"] * aumenta)
        D = np.minimum(D0 + resp * (L - L0), 0.98 * L)
        return L, D

    def z_riesgo(L, D):
        tp = d["tipo_pago"].to_numpy()
        return (r["uso"] * (D / L - 0.4) + r["carga"] * (D / y) + r["minimo"] * (tp == "minimo")
                + r["revolvente"] * (tp == "revolvente") + r["ln_ingreso"] * ln_y.to_numpy()
                + r["antiguedad_6_11"] * (d["antiguedad"].to_numpy() == "6-11")
                + r["atraso_previo"] * d["atraso_tarjeta_desde_jun23"].to_numpy()
                + r["informal"] * (1 - d["formal"].to_numpy())
                + r["ingreso_variable"] * d["ingreso_variable"].to_numpy()
                + r["nomina_en_banco"] * d["nomina_en_banco"].to_numpy()
                + r["consultas_buro"] * d["consultas_buro_6m"].to_numpy()
                + r["u_sd"] * u + r["choque_efecto"] * choque)

    L_c, D_c = estado(np.zeros(n))
    L_t, D_t = estado(acepta.astype(float))
    zc, zt = z_riesgo(L_c, D_c), z_riesgo(L_t, D_t)
    ctrl_eleg = eleg.to_numpy()
    a0 = biseccion(lambda a: logistica(a + zc[ctrl_eleg]).mean() - cfg["incumplimiento_12m_control_elegibles"], -15, 5)
    p_c, p_t = logistica(a0 + zc), logistica(a0 + zt)
    inc_c, inc_t = u_inc < p_c, u_inc < p_t  # acoplamiento monótono

    def valor(L, D, inc):
        prom = 0.5 * (D0 + D)  # saldo promedio en 12 meses (rampa lineal)
        meses = np.where(inc, mes_inc - 1, cfg["horizonte_meses"]) / 12
        tasa = np.where(nt, cfg["tasa_efectiva_no_totaleros"], 0.0)
        ingreso = prom * tasa * meses
        fondeo = prom * cfg["costo_fondeo"] * meses
        ead = D + cfg["disposicion_al_incumplir"] * np.maximum(L - D, 0)
        perdida = np.where(inc, cfg["severidad"] * ead, 0.0)
        return ingreso - fondeo - perdida, ead

    v_c, ead_c = valor(L_c, D_c, inc_c)
    v_t, ead_t = valor(L_t, D_t, inc_t)
    d["acepta_si_oferta"] = acepta.astype(int)
    d["respuesta_deuda"] = resp
    d["u_oculto"] = u
    d["choque_ingreso"] = choque.astype(int)
    d["prob_incumplimiento_control"] = p_c
    d["prob_incumplimiento_oferta"] = p_t
    for suf, L, D, inc, v, ead in [("control", L_c, D_c, inc_c, v_c, ead_c), ("oferta", L_t, D_t, inc_t, v_t, ead_t)]:
        d[f"limite_12m_si_{suf}"] = L
        d[f"saldo_12m_si_{suf}"] = D
        d[f"incumple_12m_si_{suf}"] = inc.astype(int)
        d[f"exposicion_si_{suf}"] = np.where(inc, ead, np.nan)
        d[f"valor_neto_12m_si_{suf}"] = v

    # Resultados observados según el grupo asignado (solo elegibles)
    of = d["grupo"] == "oferta"
    ex = d["grupo"] != ""
    d["acepta_oferta"] = np.where(of, d["acepta_si_oferta"], np.nan)
    for c in ["limite_12m", "saldo_12m", "incumple_12m", "exposicion", "valor_neto_12m"]:
        d[c] = np.where(of, d[f"{c}_si_oferta"], np.where(ex, d[f"{c}_si_control"], np.nan))

    previas = ["id_tarjeta"] + COLS_ENIF + ["ingreso_mensual"] + SINTETICAS + ["tipo_tarjeta", "limite", "antiguedad", "aumento_reciente",
               "tipo_pago", "atraso_6m", "saldo_previo", "uso_previo", "carga_previa", "score_buro",
               "elegible", "estrato", "grupo"]
    obs = ["acepta_oferta", "limite_12m", "saldo_12m", "incumple_12m", "exposicion", "valor_neto_12m"]
    ocultos = ["acepta_si_oferta", "respuesta_deuda", "u_oculto", "choque_ingreso",
               "prob_incumplimiento_control", "prob_incumplimiento_oferta"] + [
        f"{c}_si_{s}" for s in ["control", "oferta"]
        for c in ["limite_12m", "saldo_12m", "incumple_12m", "exposicion", "valor_neto_12m"]]
    SALIDA.mkdir(parents=True, exist_ok=True)
    d[previas + obs + ocultos].to_csv(SALIDA / "tarjetas_verdad.csv.gz", index=False)

    # Controles
    e = d[eleg]
    efecto = (e["valor_neto_12m_si_oferta"] - e["valor_neto_12m_si_control"])
    por_estrato = e.assign(ef=efecto).groupby("estrato").agg(
        n=("ef", "size"), efecto_valor=("ef", "mean"),
        inc_control=("incumple_12m_si_control", "mean"), inc_oferta=("incumple_12m_si_oferta", "mean"))
    ofe, ctl = e[e["grupo"] == "oferta"], e[e["grupo"] == "control"]
    controles = {
        "n_tarjetas": n, "n_elegibles": int(eleg.sum()),
        "n_oferta": int(len(ofe)), "n_control": int(len(ctl)),
        "mezcla_tipo": d["tipo_tarjeta"].value_counts(normalize=True).round(4).to_dict(),
        "limite_medio_tipo": d.groupby("tipo_tarjeta")["limite"].mean().round(0).to_dict(),
        "saldo_medio": float(d["saldo_previo"].mean()),
        "objetivo_saldo_medio": cfg["saldo_medio_objetivo"],
        "no_totaleros_tarjetas": float(nt.mean()),
        "no_totaleros_saldo": float(d.loc[nt, "saldo_previo"].sum() / d["saldo_previo"].sum()),
        "minimo_entre_no_totaleros": float(es_min[nt].mean()),
        "uso_medio_por_tipo_pago": d.groupby("tipo_pago")["uso_previo"].mean().round(3).to_dict(),
        "incumplimiento_12m_control_elegibles": float(e["incumple_12m_si_control"].mean()),
        "incumplimiento_12m_oferta_elegibles": float(e["incumple_12m_si_oferta"].mean()),
        "aceptacion_media": float(e["acepta_si_oferta"].mean()),
        "respuesta_deuda_media_aceptan": float(
            ((e["saldo_12m_si_oferta"] - e["saldo_12m_si_control"])
             / (e["limite_12m_si_oferta"] - e["limite_12m_si_control"]).replace(0, np.nan)).mean()),
        "valor_neto_control_medio": float(e["valor_neto_12m_si_control"].mean()),
        "efecto_verdadero_itt_valor": float(efecto.mean()),
        "efecto_estimado_dif_medias": float(ofe["valor_neto_12m"].mean() - ctl["valor_neto_12m"].mean()),
        "efecto_por_estrato": por_estrato.round(4).reset_index().to_dict(orient="records"),
        "parametros_calibrados": {"a_no_totalero": a_nt, "a_minimo": a_min, "escala_uso_totalero": st,
                                  "escala_uso_no_totalero": sr, "intercepto_riesgo": a0},
    }
    controles["perfiles_enif"] = int(len(p))
    controles["perfiles_ingreso_imputado"] = float(p["ingreso_imputado"].mean())
    controles["ingreso_mediano_por_tipo"] = d.groupby("tipo_tarjeta")["ingreso_mensual"].median().round(0).to_dict()
    controles["no_totalero_por_formal"] = d.groupby("formal")["tipo_pago"].apply(lambda s: (s != "totalero").mean()).round(3).to_dict()
    controles["incumplimiento_control_por_atraso_previo"] = e.groupby("atraso_tarjeta_desde_jun23")["incumple_12m_si_control"].mean().round(4).to_dict()
    rep = {"config": cfg, "controles": controles,
           "entradas_sha256": {ENIF.name: sha256(ENIF)}}
    REPORTE.write_text(json.dumps(rep, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    return rep


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Uso: python simulacion/generar_base_tarjetas.py <enif_2024_bd_csv.zip> [carpeta de salida]")
    ENIF = Path(sys.argv[1])
    if len(sys.argv) == 3:
        SALIDA = Path(sys.argv[2])
        REPORTE = SALIDA / "calibracion_tarjetas.json"
    print(json.dumps(generar()["controles"], indent=2, ensure_ascii=False, default=float))
