"""Figuras de resultados para el README (SVG escrito a mano, sin matplotlib).

Salidas en docs/figuras/:
  - efecto_por_estrato.svg    : efecto de la oferta por estrato, IC 95% y decisión
  - inferencia_aleatorizacion.svg : distribución del efecto bajo 2,000 re-sorteos
"""
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"
FIGURAS = RAIZ / "docs" / "figuras"
FIGURAS.mkdir(parents=True, exist_ok=True)

TINTA, GRIS, REJILLA = "#1f2933", "#7b8794", "#e4e7eb"
ROJO, NEUTRO, AZUL = "#c2410c", "#9aa5b1", "#2563eb"
FUENTE = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"


def texto(x, y, contenido, tam=12, color=TINTA, ancla="start", peso="normal"):
    return (f"<text x='{x:.1f}' y='{y:.1f}' font-size='{tam}' fill='{color}' "
            f"text-anchor='{ancla}' font-weight='{peso}' {FUENTE}>{escape(str(contenido))}</text>")


def lienzo(ancho, alto, cuerpo):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{ancho}' height='{alto}' "
            f"viewBox='0 0 {ancho} {alto}'><rect width='100%' height='100%' fill='white'/>"
            f"{''.join(cuerpo)}</svg>")


def pesos(v):
    return f"−${abs(v):,.0f}" if v < 0 else f"+${v:,.0f}"


# ---------------------------------------------------------------------------
# Figura 3: efecto por estrato (forest plot)
# ---------------------------------------------------------------------------
est = pd.read_csv(SALIDA / "06_efecto_por_estrato.csv")
pri = pd.read_csv(SALIDA / "06_efecto_principal.csv").iloc[0]

filas = [(f"{r.estrato.split('|')[0].replace('-', '–')} meses · {r.estrato.split('|')[1]}",
          r.tau_s, r.tau_s - 1.96 * r.ee, r.tau_s + 1.96 * r.ee, r.decision)
         for r in est.itertuples()]
filas.append(("Todas las elegibles (ITT)", pri.efecto, pri.ic95_inf, pri.ic95_sup, "PROMEDIO"))

ancho, fila, arriba = 900, 36, 92
alto = arriba + fila * len(filas) + 90
x0, ancho_eje = 230, 560
lo, hi = -7000, 2000
X = lambda v: x0 + (v - lo) / (hi - lo) * ancho_eje

c = [texto(20, 30, "Efecto de la oferta sobre el valor neto a 12 meses", 17, peso="600"),
     texto(20, 52, "Pesos por tarjeta asignada (oferta − control) e intervalo de confianza de 95%", 12, GRIS),
     texto(20, 70, "Color: decisión según la regla preregistrada (prueba unilateral con corrección de Holm)", 12, GRIS)]

for v in range(lo, hi + 1, 1000):
    color = TINTA if v == 0 else REJILLA
    c.append(f"<line x1='{X(v):.1f}' y1='{arriba - 6}' x2='{X(v):.1f}' "
             f"y2='{arriba + fila * len(filas)}' stroke='{color}' stroke-width='{1.4 if v == 0 else 1}'/>")
    c.append(texto(X(v), arriba + fila * len(filas) + 18, f"{v:,}", 11, GRIS, "middle"))

for i, (nombre, tau, li, ls, dec) in enumerate(filas):
    y = arriba + i * fila + fila / 2
    if dec == "PROMEDIO":
        c.append(f"<line x1='20' y1='{y - fila / 2:.1f}' x2='{ancho - 20}' y2='{y - fila / 2:.1f}' stroke='{GRIS}'/>")
        color = TINTA
    else:
        color = ROJO if "destruye" in dec else NEUTRO
    c.append(texto(x0 - 14, y + 4, nombre, 12, TINTA, "end", "600" if dec == "PROMEDIO" else "normal"))
    c.append(f"<line x1='{X(max(li, lo)):.1f}' y1='{y:.1f}' x2='{X(min(ls, hi)):.1f}' y2='{y:.1f}' "
             f"stroke='{color}' stroke-width='2.5'/>")
    if dec == "PROMEDIO":
        d = 7
        c.append(f"<polygon points='{X(tau) - d:.1f},{y:.1f} {X(tau):.1f},{y - d:.1f} "
                 f"{X(tau) + d:.1f},{y:.1f} {X(tau):.1f},{y + d:.1f}' fill='{color}'/>")
    else:
        c.append(f"<circle cx='{X(tau):.1f}' cy='{y:.1f}' r='5.5' fill='{color}'/>")
    c.append(texto(ancho - 20, y + 4, pesos(tau), 12, color, "end", "600"))

yl = alto - 30
c.append(f"<circle cx='30' cy='{yl - 4}' r='5.5' fill='{ROJO}'/>")
c.append(texto(42, yl, "No ofrecer: destruye valor", 12))
c.append(f"<circle cx='240' cy='{yl - 4}' r='5.5' fill='{NEUTRO}'/>")
c.append(texto(252, yl, "No ofrecer: evidencia insuficiente", 12))
c.append(texto(520, yl, "Ningún estrato cumple la regla para ofrecer", 12, GRIS))
(FIGURAS / "efecto_por_estrato.svg").write_text(lienzo(ancho, alto, c), encoding="utf-8")


# ---------------------------------------------------------------------------
# Figura 4: inferencia por aleatorización
# ---------------------------------------------------------------------------
perm = pd.read_csv(SALIDA / "06_permutaciones.csv")["tau_permutado"].to_numpy()
sens = pd.read_csv(SALIDA / "06_sensibilidad.csv")
fila_b = sens[sens["modelo"].str.startswith("(b)")].iloc[0]
obs, p = fila_b["efecto"], fila_b["p_valor"]

ancho, alto = 900, 380
x0, ancho_eje, base, alto_eje = 70, 790, 300, 200
lo, hi = -250, 250
bordes = np.arange(lo, hi + 1, 12.5)
cuentas, _ = np.histogram(np.clip(perm, lo, hi - 1e-9), bins=bordes)
X = lambda v: x0 + (v - lo) / (hi - lo) * ancho_eje

c = [texto(20, 30, "¿Podría el efecto ser pura suerte del sorteo?", 17, peso="600"),
     texto(20, 52, f"Efecto estimado en {len(perm):,} re-sorteos ficticios dentro de los estratos "
                   f"(gris) frente al efecto observado (rojo)", 12, GRIS)]
for v in range(lo, hi + 1, 50):
    c.append(f"<line x1='{X(v):.1f}' y1='{base - alto_eje}' x2='{X(v):.1f}' y2='{base}' stroke='{REJILLA}'/>")
    c.append(texto(X(v), base + 18, f"{v:,}", 11, GRIS, "middle"))
for k, n in enumerate(cuentas):
    h = n / cuentas.max() * alto_eje
    c.append(f"<rect x='{X(bordes[k]) + 1:.1f}' y='{base - h:.1f}' "
             f"width='{X(bordes[k + 1]) - X(bordes[k]) - 2:.1f}' height='{h:.1f}' fill='{NEUTRO}'/>")
c.append(f"<line x1='{X(obs):.1f}' y1='{base - alto_eje - 10}' x2='{X(obs):.1f}' y2='{base}' "
         f"stroke='{ROJO}' stroke-width='2.5'/>")
c.append(texto(X(obs) + 8, base - alto_eje + 4, f"Observado: {pesos(obs)}", 12, ROJO, peso="600"))
c.append(texto(X(obs) + 8, base - alto_eje + 22, f"p = {p:.4f}", 12, ROJO))
c.append(texto(x0 + ancho_eje / 2, base + 44, "Efecto estimado (pesos por tarjeta)", 12, GRIS, "middle"))
(FIGURAS / "inferencia_aleatorizacion.svg").write_text(lienzo(ancho, alto, c), encoding="utf-8")

print("Figuras en", FIGURAS)
