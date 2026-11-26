-- ===========================================================================
-- Paso 5: cargar los resultados a 12 meses y hacer los controles de llegada
-- ===========================================================================
-- Corresponde a la sección 9 del plan preregistrado (docs/plan_preregistrado.md).
-- Aquí NO se estima ningún efecto: solo se verifica que los datos llegaron
-- completos y son coherentes con el diseño.
--
-- Requiere: tablas elegibles y asignacion (sql/01 y sql/04) y el archivo
-- data/tarjetas_resultados_12m.csv (descomprimido del .csv.gz).
--
-- Cómo correrlo: con psql, desde la carpeta raíz del proyecto:
--   psql -d <tu_base> -f sql/05_resultados_controles.sql
-- ===========================================================================

\encoding UTF8


-- ---------------------------------------------------------------------------
-- 1. Cargar la tabla de resultados
-- ---------------------------------------------------------------------------
-- acepta_oferta y exposicion pueden venir vacías (NULL):
--   acepta_oferta solo existe en el grupo oferta;
--   exposicion solo existe si la tarjeta incumplió.

DROP TABLE IF EXISTS resultados_12m;

CREATE TABLE resultados_12m (
    id_tarjeta      bigint  PRIMARY KEY,
    grupo           text    NOT NULL CHECK (grupo IN ('oferta', 'control')),
    acepta_oferta   numeric,
    limite_12m      numeric NOT NULL,
    saldo_12m       numeric NOT NULL,
    incumple_12m    smallint NOT NULL CHECK (incumple_12m IN (0, 1)),
    exposicion      numeric,
    valor_neto_12m  numeric NOT NULL
);

\copy resultados_12m FROM 'data/tarjetas_resultados_12m.csv' WITH (FORMAT csv, HEADER true)


-- ---------------------------------------------------------------------------
-- 2. ¿Llegó un resultado por cada tarjeta asignada, y con su mismo grupo?
-- ---------------------------------------------------------------------------
-- Las tres columnas deben dar 0.

SELECT
    COUNT(*) FILTER (WHERE r.id_tarjeta IS NULL)                 AS asignadas_sin_resultado,
    COUNT(*) FILTER (WHERE a.id_tarjeta IS NULL)                 AS resultados_no_asignados,
    COUNT(*) FILTER (WHERE a.grupo IS DISTINCT FROM r.grupo
                       AND a.id_tarjeta IS NOT NULL
                       AND r.id_tarjeta IS NOT NULL)             AS grupo_distinto
FROM asignacion AS a
FULL OUTER JOIN resultados_12m AS r
    ON a.id_tarjeta = r.id_tarjeta;


-- ---------------------------------------------------------------------------
-- 3. ¿La aceptación solo existe en el grupo oferta?
-- ---------------------------------------------------------------------------
-- En control, acepta_oferta debe estar vacía en todas las filas.
-- En oferta, debe valer 0 o 1 en todas. La tasa de aceptación es un
-- resultado descriptivo previsto en el plan (sección 3).

SELECT
    grupo,
    COUNT(*)                                                AS tarjetas,
    COUNT(*) FILTER (WHERE acepta_oferta IS NULL)           AS aceptacion_vacia,
    COUNT(*) FILTER (WHERE acepta_oferta IN (0, 1))         AS aceptacion_0_o_1,
    ROUND(100.0 * AVG(acepta_oferta), 1)                    AS pct_acepta
FROM resultados_12m
GROUP BY grupo
ORDER BY grupo DESC;


-- ---------------------------------------------------------------------------
-- 4. ¿El límite subió en quienes aceptaron?
-- ---------------------------------------------------------------------------
-- Se compara el límite del mes 12 contra el del mes 0. Quienes aceptaron
-- deberían tener una razón cercana a 1.25 (el aumento ofrecido). Es un
-- control de que el tratamiento ocurrió, no una estimación de efecto.

SELECT
    r.grupo,
    COALESCE(r.acepta_oferta::text, 'n/a')                 AS acepto,
    COUNT(*)                                               AS tarjetas,
    ROUND(AVG(r.limite_12m / e.limite), 3)                 AS razon_limite_promedio,
    ROUND(100.0 * AVG((r.limite_12m > e.limite)::int), 1)  AS pct_limite_subio
FROM resultados_12m AS r
JOIN elegibles AS e
    ON r.id_tarjeta = e.id_tarjeta
GROUP BY r.grupo, r.acepta_oferta
ORDER BY r.grupo DESC, r.acepta_oferta;


-- ---------------------------------------------------------------------------
-- 5. ¿La exposición es coherente con el incumplimiento?
-- ---------------------------------------------------------------------------
-- exposicion debe existir solo cuando incumple_12m = 1. Las dos columnas
-- deben dar 0.

SELECT
    COUNT(*) FILTER (WHERE incumple_12m = 1 AND exposicion IS NULL)     AS incumple_sin_exposicion,
    COUNT(*) FILTER (WHERE incumple_12m = 0 AND exposicion IS NOT NULL) AS exposicion_sin_incumplir
FROM resultados_12m;
