# Fuentes públicas usadas para calibrar la base de tarjetas

Extracto de la documentación de la carpeta de simulación (23-11-2026), donde se guardan las copias locales de estos archivos. Contiene cifras públicas y anclas de la literatura, no el mecanismo generador completo.

## Evidencia mexicana sobre aumentos de línea
- Castellanos, Jiménez-Hernández, Mahajan, Alcaraz Prous y Seira, "Contract Terms, Employment Shocks, and Default in Credit Cards", NBER WP 24849 (jul-2018, revisado nov-2024): https://www.nber.org/system/files/working_papers/w24849/revisions/w24849.rev4.pdf. Versión previa: "The Difficulties of Financial Inclusion via Large Banks: Evidence from Mexico" (borrador 27-03-2019): https://www.povertyactionlab.org/sites/default/files/research-paper/The-Difficulties-of-Financial-Inclusion-via-Large-Banks_Castellanos-et-al_March2019.pdf
  - RCT con ≈144,000 tarjetahabientes de un banco grande mexicano, tarjeta para clientes con poco historial; se aleatorizaron tasa de interés y pago mínimo (no el límite) durante 26 meses. Según el resumen: incumplimiento 19% en 26 meses; bajar la tasa 30 pp reduce el incumplimiento 2.5 pp; duplicar el pago mínimo +0.8 pp durante el experimento (no releído en el texto).
  - Respuesta de la deuda al límite (verificado, rev4 p. 63): a 12 meses, 100 pesos de aumento de límite se traducen en 32 pesos de deuda adicional; con IV, 73 pesos. Heterogeneidad: 69 pesos en el estrato "6–11 Month, Min Payer" y 3 pesos en "24+ Month, Full Payer".
  - Advertencia: esa respuesta no viene de la aleatorización (estimación observacional con el método de Gross y Souleles, 2002, e IV) y la población es de bajo ingreso y poco historial.
  - Verificado en la copia local `w24849.rev4.pdf` (23-11-2026):
    - Marco muestral (sec. 2, p. 7): tarjetahabientes que pagaron al menos el mínimo en cada uno de los últimos 6 meses; esa restricción excluyó al 6.7%. Apoya la regla "sin atraso en 6 meses".
    - Estratos (sec. 4, p. 14): antigüedad 6–12, 12–24 y 24+ meses × pago en los últimos 12 meses: *full payer* (pagó el total los 12 meses), *partial payer* (pago promedio > 1.5 × mínimo promedio) y *poor payer* (< 1.5 × mínimo). El banco los usaba como predictores internos de incumplimiento. El umbral de 1.5 difiere de la definición de `tipo_pago` en nuestra base.
    - No hay regla de elegibilidad sobre aumentos recientes. Sí indica (p. OA-21) que el banco revisaba los límites con plazos predeterminados desde el último cambio.

## Banxico, Indicadores básicos de tarjetas de crédito, junio de 2025
https://www.banxico.org.mx/publicaciones-y-prensa/rib-tarjetas-de-credito/%7BEDFAC909-76C7-749D-778B-859D724250E2%7D.pdf — cartera comparable (excluye tarjetas no usadas y de uso restringido).
- Sistema: IMOR de tarjetas 3.3% (p. 6; indicador de saldo); 26.5 millones de tarjetas; saldo 556,086 millones; límite promedio 69,289; no totaleros 42.1% de las tarjetas y 64.3% del saldo; tasa efectiva promedio ponderada (TEPP) de no totaleros 37.1%. De los no totaleros: 24.2% pagó el mínimo, 70.8% más del mínimo y 5.0% no cubrió el mínimo (nota 26).
- Banco de referencia (cuadros 4, 5, 7, 8, 9 y 10): 3,435 mil tarjetas; saldo 92,583 millones; no totaleros 31.4% de las tarjetas y 58.3% del saldo; TEPP de no totaleros 37.3%. Clásica 251 mil (límite promedio 62 mil); Oro 2,928 mil (64 mil); Platino 255 mil (199 mil).

## Banxico, Circular 34/2010 (Reglas de tarjetas de crédito), texto compilado
https://www.banxico.org.mx/marco-normativo/normativa-emitida-por-el-banco-de-mexico/circular-34-2010/%7B0C55B906-6DB4-6B88-FED0-67987E9FB3CC%7D.pdf
- Numeral 4.1: pago mínimo = el mayor entre (1.5% del saldo revolvente + intereses e IVA) y 1.25% del límite.
- No se encontró regla sobre aumentos de límite; un contrato de adhesión de Banorte (resultado de búsqueda, no leído) exige aceptación expresa del titular. Por eso el tratamiento es una oferta.

## ENIF 2024 (INEGI y CNBV), perfiles individuales
https://www.inegi.org.mx/contenidos/programas/enif/2024/microdatos/enif_2024_bd_csv.zip — tabla TMODULO (13,502 personas, factor FAC_PER); se usaron las 2,196 personas con tarjeta de crédito bancaria (P6_2_2 = 1).
- Discrepancia en el diccionario: P6_2_2 tiene etiqueta de tenencia de tarjeta bancaria pero texto de pregunta de atraso; se tomó como tenencia porque P6_3_2 (atrasos) se aplica solo a esas personas.
- Ingreso individual por trabajo (P3_11A × periodicidad P3_11B), con imputación y piso de 7,500 pesos (ver diccionario).

## Pistas no leídas
- Ponce, Seira y Zamarripa, "Borrowing on the Wrong Credit Card? Evidence from Mexico" (documento de trabajo de Banxico).
- Banxico, "Evolución de la calidad de los usuarios de tarjetas de crédito en México".
