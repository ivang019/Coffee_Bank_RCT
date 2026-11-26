-- ===========================================================================
-- Paso 1 del diseño: elegibilidad y estratos
-- ===========================================================================
-- Cómo correrlo: con psql, desde la carpeta raíz del proyecto (las rutas de
-- \copy son relativas a ella):
--
--   psql -d <tu_base> -f sql/01_elegibilidad_estratos.sql
--
-- En la PSQL Tool de pgAdmin: primero \cd '<ruta del proyecto>' y luego
-- \i sql/01_elegibilidad_estratos.sql. Se usa psql (no la Query Tool)
-- porque \copy solo existe en psql.
--
-- Reglas de elegibilidad (ver docs/fuentes.md):
--   1. antigüedad >= 6 meses          respaldo: Castellanos et al., p. 14
--   2. sin aumento de límite en 6 m   decisión de negocio propia
--   3. sin atraso en los últimos 6 m  respaldo: Castellanos et al., p. 7
--
-- Estratos: antigüedad (6-11, 12-23, 24+) × tipo_pago (totalero, revolvente,
-- minimo) = 9 casillas.
-- ===========================================================================

\encoding UTF8


-- ---------------------------------------------------------------------------
-- 1. Cascada de exclusiones
-- ---------------------------------------------------------------------------
-- CASE revisa las reglas EN ORDEN y se detiene en la primera que se cumple.
-- Así, una tarjeta que incumple dos reglas se cuenta solo en la primera, y
-- la cascada suma exactamente 300,000.
--
-- SUM(COUNT(*)) OVER () es una "función de ventana": suma los conteos de
-- todas las filas del resultado, para sacar el porcentaje de cada una.

DROP TABLE IF EXISTS cascada_elegibilidad;

CREATE TEMP TABLE cascada_elegibilidad AS
WITH clasificacion AS (
    SELECT
        CASE
            WHEN antiguedad = '<6'     THEN '1. Sale: antigüedad menor a 6 meses'
            WHEN aumento_reciente = 1  THEN '2. Sale: aumento de límite en 6 meses'
            WHEN atraso_6m = 1         THEN '3. Sale: atraso en 6 meses'
            ELSE                            '4. Elegible'
        END AS motivo
    FROM tarjetas_mes0
)
SELECT
    motivo,
    COUNT(*)                                          AS tarjetas,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_cartera
FROM clasificacion
GROUP BY motivo
ORDER BY motivo;

SELECT * FROM cascada_elegibilidad;


-- ---------------------------------------------------------------------------
-- 2. Tabla de elegibles con su estrato
-- ---------------------------------------------------------------------------
-- CREATE TABLE ... AS SELECT guarda el resultado de la consulta como tabla.
-- El operador || une textos: '24+' || '|' || 'totalero' = '24+|totalero'.

DROP TABLE IF EXISTS elegibles;

CREATE TABLE elegibles AS
SELECT
    t.*,
    t.antiguedad || '|' || t.tipo_pago AS estrato
FROM tarjetas_mes0 AS t
WHERE t.antiguedad <> '<6'
  AND t.aumento_reciente = 0
  AND t.atraso_6m = 0;

ALTER TABLE elegibles ADD PRIMARY KEY (id_tarjeta);

-- Control: deben ser 230,759.
SELECT COUNT(*) AS total_elegibles FROM elegibles;


-- ---------------------------------------------------------------------------
-- 3. Elegibles por estrato
-- ---------------------------------------------------------------------------
-- 3a. Formato "tabla cruzada": antigüedad en filas, tipo de pago en columnas.
--     COUNT(*) FILTER (WHERE ...) cuenta solo las filas que cumplen la
--     condición. El CASE del ORDER BY ordena la antigüedad de menor a mayor
--     (alfabéticamente, '12-23' quedaría antes que '6-11').

SELECT
    antiguedad,
    COUNT(*) FILTER (WHERE tipo_pago = 'totalero')   AS totalero,
    COUNT(*) FILTER (WHERE tipo_pago = 'revolvente') AS revolvente,
    COUNT(*) FILTER (WHERE tipo_pago = 'minimo')     AS minimo,
    COUNT(*)                                         AS total
FROM elegibles
GROUP BY antiguedad
ORDER BY CASE antiguedad WHEN '6-11' THEN 1 WHEN '12-23' THEN 2 ELSE 3 END;

-- 3b. Formato "largo": una fila por estrato, con su peso en la población
--     elegible. Este formato es el que usa Python para el análisis de poder.

DROP TABLE IF EXISTS elegibles_por_estrato;

CREATE TEMP TABLE elegibles_por_estrato AS
SELECT
    estrato,
    COUNT(*)                                          AS n,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_elegibles
FROM elegibles
GROUP BY estrato
ORDER BY estrato;

SELECT * FROM elegibles_por_estrato;


-- ---------------------------------------------------------------------------
-- 4. Exportar a CSV para Python
-- ---------------------------------------------------------------------------
-- \copy escribe el archivo en tu computadora. Cada \copy debe ir en UNA línea.

\copy cascada_elegibilidad TO 'outputs/01_cascada_elegibilidad.csv' WITH (FORMAT csv, HEADER true)
\copy elegibles_por_estrato TO 'outputs/01_elegibles_por_estrato.csv' WITH (FORMAT csv, HEADER true)
\copy elegibles TO 'outputs/01_elegibles.csv' WITH (FORMAT csv, HEADER true)
