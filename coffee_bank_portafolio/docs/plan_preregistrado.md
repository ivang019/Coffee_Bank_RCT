# Plan de análisis preregistrado
### Oferta de aumento de límite en tarjetas de crédito · Coffee Bank

| | |
|---|---|
| **Versión** | 1.0 · **congelada el 25 de noviembre de 2026** (huella SHA-256 registrada en `docs/estado.md`) |
| **Estado** | Asignación hecha y balanceada; **resultados aún no observados** |
| **Unidad** | Tarjeta de crédito |
| **Muestra** | 230,759 tarjetas elegibles: 115,381 oferta · 115,378 control |
| **Semilla de asignación** | `20261124` |
| **Huella de la asignación** | SHA-256 de `outputs/asignacion_id_grupo.csv`: `8F454F6F…A8FD7854` |
| **Datos** | Sintéticos. Coffee Bank es un banco ficticio; su cartera se calibró con cifras públicas de Banxico. No son clientes reales. |

> **Regla de este documento.** Todo lo que aquí se describe se decidió **antes** de conocer los resultados. Cualquier análisis que no aparezca aquí se reportará como **exploratorio**.

---

## Resumen ejecutivo

- **Decisión de negocio:** ¿conviene ofrecer un aumento de 25% en el límite? ¿A quién?
- **Diseño:** experimento aleatorio estratificado en 9 grupos de clientes (antigüedad × forma de pago), mitad oferta y mitad control.
- **Métrica principal:** valor neto a 12 meses por tarjeta asignada (intereses − fondeo − pérdidas).
- **Regla de decisión:** ofrecer el aumento solo en los grupos donde el efecto sea **positivo con confianza estadística**, corrigiendo por haber probado 9 grupos.

---

## 1. La pregunta

Un aumento de límite tiene dos caras:

| Lado bueno | Lado malo |
|---|---|
| El cliente usa más la tarjeta y genera más **intereses**. | El cliente se endeuda más y puede **dejar de pagar**. |

Evidencia previa sugiere que el lado bueno existe. En un banco mexicano, por cada 100 pesos de límite extra la deuda subió 32 pesos a 12 meses, y 69 pesos en los clientes nuevos que pagan el mínimo ([Castellanos et al., NBER WP 24849](https://www.nber.org/system/files/working_papers/w24849/revisions/w24849.rev4.pdf), rev. nov-2024, Tabla OA-14). Pero esa estimación **no es experimental** y **no mide la rentabilidad**. Este experimento sí mide ambas cosas.

**Pregunta causal:** ¿cuál es el efecto de **ofrecer** el aumento sobre el valor neto que deja cada tarjeta en 12 meses?

---

## 2. Diseño del experimento

```mermaid
flowchart TD
    A["Cartera total<br/>300,000 tarjetas"] --> B{"¿Antigüedad ≥ 6 meses?"}
    B -- "No · 23,896" --> X1["Fuera"]
    B -- Sí --> C{"¿Sin aumento de límite<br/>en 6 meses?"}
    C -- "No · 41,597" --> X2["Fuera"]
    C -- Sí --> D{"¿Sin atraso<br/>en 6 meses?"}
    D -- "No · 3,748" --> X3["Fuera"]
    D -- Sí --> E["Elegibles<br/>230,759 (76.9%)"]
    E --> F["9 estratos<br/>antigüedad × forma de pago"]
    F --> G["Sorteo 50/50 dentro de cada estrato<br/>semilla 20261124"]
    G --> H["Oferta<br/>115,381"]
    G --> I["Control<br/>115,378"]
    H --> J["Resultados a 12 meses"]
    I --> J
```

### 2.1 Elegibilidad

| Regla | Tarjetas que excluye | Justificación |
|---|---|---|
| Antigüedad ≥ 6 meses | 23,896 (8.0%) | Se necesita historia de pago para evaluar al cliente. Castellanos et al., sec. 4, p. 14. |
| Sin aumento de límite en 6 meses | 41,597 (13.9%) | Decisión de negocio: no superponer dos aumentos ni mezclar sus efectos. |
| Sin atraso en 6 meses | 3,748 (1.2%) | No ampliar crédito a quien ya falla. Castellanos et al., sec. 2, p. 7. |

Las reglas se aplican en ese orden; cada tarjeta se cuenta en la primera que incumple.

### 2.2 Estratos y precisión

Los estratos combinan **antigüedad** y **forma de pago**, las dos variables que el banco del estudio de referencia usaba para predecir el incumplimiento.

| Antigüedad \ Pago | Totalero | Revolvente | Mínimo | Total |
|---|---:|---:|---:|---:|
| **6–11 meses** | 17,210 | 5,554 | 1,943 | 24,707 |
| **12–23 meses** | 26,454 | 8,324 | 3,098 | 37,876 |
| **24+ meses** | 117,164 | 37,211 | 13,801 | 168,176 |
| **Total** | 160,828 | 51,089 | 18,842 | **230,759** |

![Tamaño y precisión por estrato](figuras/estratos_tamano_mde.svg)

**Efecto mínimo detectable (MDE).** Es el efecto más pequeño que el experimento puede distinguir del azar:

$$
\text{MDE}_s = \left(z_{1-\alpha/2} + z_{1-\beta}\right)\,\sigma\,\sqrt{\frac{1}{p(1-p)\,n_s}}
$$

donde $n_s$ es el número de tarjetas del estrato, $p = 0.5$ la proporción en oferta, $1-\beta = 0.80$ el poder y $\sigma$ la desviación estándar del resultado. Como $\sigma$ aún no se conoce, el MDE se expresa en desviaciones estándar. Con corrección de Bonferroni, $\alpha = 0.05/9$:

- **Efecto promedio** (todas las elegibles): **0.012 σ**.
- **Estrato más chico** (6–11 meses, mínimo; $n = 1{,}943$): **0.164 σ**, un efecto pequeño-moderado. No se juntan estratos.

### 2.3 Asignación

Dentro de cada estrato $s$ se ordenan las tarjetas por identificador, se barajan con un generador de números aleatorios de semilla fija y la primera mitad recibe la oferta. Si el estrato tiene un número impar de tarjetas, la sobrante se asigna también al azar. Así:

$$
\Pr(Z_i = 1 \mid \text{estrato } s) = \tfrac{1}{2} \quad \text{para todos los estratos.}
$$

donde $Z_i = 1$ si la tarjeta $i$ recibió la oferta y $Z_i = 0$ si quedó en control.

### 2.4 Balance

Se compararon 76 características del mes 0 con la **diferencia estandarizada de medias**:

$$
\text{SMD}_k = \frac{\bar{x}_{k,\text{oferta}} - \bar{x}_{k,\text{control}}}{\sqrt{\left(s^2_{k,\text{oferta}} + s^2_{k,\text{control}}\right)/2}}
$$

| Indicador | Resultado | Referencia |
|---|---|---|
| Máximo \|SMD\| | **0.014** | Buen balance si < 0.10 (Austin, 2009) |
| Variables con p < 0.05 | 3 | ≈ 3.8 esperadas por azar entre 76 |
| Peor \|SMD\| dentro de un estrato | 0.126 (6–11 meses, mínimo) | Esperable en el estrato más chico con 76 variables |

![Balance entre oferta y control](figuras/balance_smd.svg)

**Decisión:** se acepta la asignación. No se vuelve a sortear.

---

## 3. Resultados que se medirán

| Tipo | Resultado | Definición |
|---|---|---|
| **Principal** | Valor neto | Intereses − costo de fondeo − pérdidas, en pesos, en 12 meses |
| Secundario | Saldo | Saldo al mes 12 |
| Secundario | Incumplimiento | 1 si llegó a 90+ días de atraso en los 12 meses |
| Secundario | Exposición por tarjeta asignada | Saldo al incumplir si incumplió; **0 si no** |
| Secundario | Límite | Límite al mes 12 |
| Descriptivo | Aceptación | Proporción del grupo oferta que aceptó |

**Notas de definición:**
- La exposición se define como $E_i \cdot \mathbb{1}[\text{incumple}_i]$, para comparar **a todas** las tarjetas. Comparar solo a las que incumplieron condicionaría en un resultado posterior a la asignación y rompería la aleatorización.
- El incumplimiento a 12 meses **no** se interpreta como mora, probabilidad de incumplimiento ni IMOR.

---

## 4. Qué se estima: el marco causal

Cada tarjeta tiene dos resultados posibles, aunque solo se observa uno:

| Símbolo | Significa |
|---|---|
| $Y_i(1)$ | Valor neto de la tarjeta $i$ **si recibe** la oferta |
| $Y_i(0)$ | Valor neto de la tarjeta $i$ **si no** la recibe |
| $Z_i$ | 1 si fue asignada a oferta |
| $D_i$ | 1 si aceptó el aumento (solo posible si $Z_i = 1$) |

El efecto de interés es el **efecto de la intención de tratar (ITT)**:

$$
\tau_{\text{ITT}} = \mathbb{E}\left[\,Y_i(1) - Y_i(0)\,\right]
$$

Se analiza **la oferta y no la aceptación** porque el banco controla a quién le ofrece, no quién acepta. Comparar a quienes aceptaron contra el control mezclaría el efecto del aumento con las diferencias entre quienes deciden aceptar y quienes no (*Mastering 'Metrics*, cap. 1).

---

## 5. Análisis principal

### 5.1 Efecto promedio

Regresión del valor neto sobre el indicador de oferta y efectos fijos de estrato:

$$
Y_i = \tau\, Z_i + \sum_{s=1}^{9} \alpha_s\, S_{is} + \varepsilon_i
$$

donde $S_{is} = 1$ si la tarjeta pertenece al estrato $s$. Como la proporción en oferta es la misma (½) en todos los estratos, $\hat{\tau}$ equivale a promediar las diferencias de cada estrato, ponderadas por su tamaño:

$$
\hat{\tau} = \sum_{s=1}^{9} \frac{n_s}{N}\,\hat{\tau}_s,
\qquad
\hat{\tau}_s = \bar{Y}_{s,\text{oferta}} - \bar{Y}_{s,\text{control}}
$$

- **Errores estándar:** robustos HC2, que no suponen la misma variabilidad en todos los estratos (Gujarati y Porter, *Econometría*, 5a. ed., cap. 11).
- **Prueba:** $H_0: \tau = 0$, dos colas, $\alpha = 0.05$.

### 5.2 Efecto por estrato

$$
\hat{\tau}_s = \bar{Y}_{s,\text{oferta}} - \bar{Y}_{s,\text{control}},
\qquad
\widehat{\text{EE}}(\hat{\tau}_s) = \sqrt{\frac{s^2_{s,\text{oferta}}}{n_{s,\text{oferta}}} + \frac{s^2_{s,\text{control}}}{n_{s,\text{control}}}}
$$

- **Prueba de heterogeneidad:** prueba conjunta de Wald de $H_0: \tau_1 = \tau_2 = \dots = \tau_9$.

### 5.3 Corrección por comparaciones múltiples (Holm)

Al probar 9 estratos, alguno puede salir "significativo" por azar. El procedimiento de Holm lo controla:

1. Ordenar los 9 p-valores de menor a mayor: $p_{(1)} \le p_{(2)} \le \dots \le p_{(9)}$.
2. Comparar cada uno con un umbral que se va relajando: $p_{(j)} \le \dfrac{\alpha}{9 - j + 1}$.
3. Se rechazan las hipótesis en orden **hasta la primera que no pasa**; de ahí en adelante, ninguna.

Garantiza que la probabilidad de declarar **al menos un** falso positivo entre los 9 estratos no supere 5%.

---

## 6. Regla de decisión

**Se recomienda ofrecer el aumento en el estrato $s$ si, y solo si**, se rechaza

$$
H_0^{(s)}:\ \tau_s \le 0
$$

con prueba de una cola y corrección de Holm al 5%. Es decir, solo donde el efecto es **positivo con confianza estadística**.

**Valor de cada política.** Se compara el valor total estimado de tres políticas:

$$
\hat{V}(\pi) = \sum_{s=1}^{9} n_s\,\hat{\tau}_s\;\mathbb{1}\left[\pi \text{ ofrece al estrato } s\right]
$$

| Política | Qué hace |
|---|---|
| Nadie | No ofrecer: $\hat{V} = 0$ por definición |
| Todos | Ofrecer a los 9 estratos |
| **Focalizada** | Ofrecer solo a los estratos que pasan la regla |

```mermaid
flowchart LR
    A["Efecto en el estrato s"] --> B{"¿τ_s > 0 con Holm?"}
    B -- Sí --> C["Ofrecer el aumento"]
    B -- No --> D{"¿τ_s < 0 con confianza?"}
    D -- Sí --> E["No ofrecer:<br/>destruye valor"]
    D -- No --> F["No ofrecer por ahora:<br/>evidencia insuficiente"]
```

---

## 7. Análisis complementarios

### 7.1 Mecanismo

Efectos ITT sobre saldo, incumplimiento, exposición y límite, con el mismo modelo de la sección 5.1. Explican **por qué** cambia el valor neto: más intereses, más pérdidas o ambos. Se reportan **sin corrección múltiple** y se presentan como apoyo, no como confirmación.

### 7.2 Efecto en quienes aceptan (LATE)

Usando la asignación como instrumento de la aceptación (*Mastering 'Metrics*, cap. 3):

$$
\tau_{\text{LATE}} = \frac{\mathbb{E}[Y_i \mid Z_i = 1] - \mathbb{E}[Y_i \mid Z_i = 0]}{\mathbb{E}[D_i \mid Z_i = 1] - \mathbb{E}[D_i \mid Z_i = 0]} = \frac{\tau_{\text{ITT}}}{\text{tasa de aceptación}}
$$

Se estima por mínimos cuadrados en dos etapas con efectos fijos de estrato. **Supuesto clave (exclusión):** la oferta solo cambia el valor neto **a través** de aceptarla. Es complementario: la decisión del banco se basa en $\tau_{\text{ITT}}$.

---

## 8. Sensibilidad

El resultado principal se repite de tres formas. La conclusión se considera robusta si no cambia de signo ni de significancia.

| Prueba | Qué verifica | Cómo |
|---|---|---|
| **Ajuste por covariables** | Que el resultado no dependa de diferencias residuales | Agregar score, ingreso, límite, saldo, uso y carga del mes 0 |
| **Inferencia por aleatorización** | Que el efecto no sea fruto del azar, sin supuestos de distribución | Repetir el sorteo 2,000 veces dentro de los estratos (semilla fija) |
| **Valores extremos** | Que unas pocas tarjetas no dominen el resultado | Recortar el valor neto en los percentiles 1 y 99 |

El p-valor de la inferencia por aleatorización es:

$$
p = \frac{1 + \#\left\{\, b : |\hat{\tau}^{(b)}| \ge |\hat{\tau}| \,\right\}}{B + 1},
\qquad B = 2{,}000
$$

donde $\hat{\tau}^{(b)}$ es el efecto estimado en el sorteo ficticio $b$.

---

## 9. Controles al recibir los resultados

- [ ] Toda tarjeta asignada tiene resultado. Si faltan, se reporta cuántas y por grupo, y se acotan los efectos (cotas de Lee).
- [ ] La aceptación solo existe en el grupo oferta.
- [ ] El límite al mes 12 sube en quienes aceptaron.

---

## 10. Análisis exploratorio

Cualquier subgrupo **fuera de los 9 estratos** (por ejemplo score, ingreso o uso del límite) es exploratorio y se analiza con **división de la muestra**:

```mermaid
flowchart LR
    A["Muestra asignada"] -->|"sorteo 50/50<br/>otra semilla fija"| B["Mitad A<br/>explorar"]
    A --> C["Mitad B<br/>confirmar"]
    B -->|"hipótesis nuevas"| C
```

Solo se reportan como hallazgos los patrones encontrados en A que se **confirmen** en B.

---

## 11. Limitaciones

| Limitación | Consecuencia |
|---|---|
| Horizonte de 12 meses | Pérdidas posteriores al mes 12 no se observan; el valor neto es de corto plazo. |
| Solo elegibles (76.9% de la cartera) | Las conclusiones no aplican a tarjetas nuevas, con aumento reciente o con atraso. |
| Un solo tamaño de aumento (25%) | No se puede inferir el efecto de aumentos de otro tamaño. |
| Datos sintéticos | Demuestra el método; los números no describen a ningún banco real. |

---

## Referencias

- Castellanos, S. G., Jiménez Hernández, D., Mahajan, A., Alcaraz Prous, E. y Seira, E. *Contract Terms, Employment Shocks, and Default in Credit Cards*. NBER Working Paper 24849, julio 2018, revisado noviembre 2024. https://www.nber.org/system/files/working_papers/w24849/revisions/w24849.rev4.pdf
- Angrist, J. D. y Pischke, J.-S. (2015). *Mastering 'Metrics: The Path from Cause to Effect*. Princeton University Press. Caps. 1 y 3.
- Gujarati, D. N. y Porter, D. C. (2010). *Econometría*, 5a. ed. McGraw-Hill. Caps. 9 y 11.
- Austin, P. C. (2009). Balance diagnostics for comparing the distribution of baseline covariates between treatment groups in propensity-score matched samples. *Statistics in Medicine*, 28(25), 3083–3107.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
- Lee, D. S. (2009). Training, wages, and sample selection: Estimating sharp bounds on treatment effects. *Review of Economic Studies*, 76(3), 1071–1102.

## Reproducibilidad

| Paso | Archivo | Herramienta |
|---|---|---|
| Elegibilidad y estratos | `sql/01_elegibilidad_estratos.sql` | PostgreSQL 18 |
| Poder | `scripts/02_poder.py` | Python 3.12 · numpy · pandas |
| Asignación | `scripts/03_asignacion.py` | Python, semilla 20261124 |
| Controles y balance | `sql/04_balance.sql` · `scripts/04_balance.py` | PostgreSQL · Python |
| Figuras | `scripts/05_figuras_diseno.py` | Python (SVG) |
