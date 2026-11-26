-- ===========================================================================
-- Paso 0: cargar la base del mes 0 sin escribir a mano los nombres de columnas
-- ===========================================================================
-- Requiere el CSV descomprimido: data/tarjetas_diseno_mes0.csv
-- (se obtiene de data/tarjetas_diseno_mes0.csv.gz).
--
-- Cómo correrlo: con psql, desde la carpeta raíz del proyecto:
--   psql -d <tu_base> -f sql/00_carga_mes0.sql
--
-- Idea: PostgreSQL lee el encabezado del CSV, escribe él mismo el
-- CREATE TABLE y después decide el tipo de cada columna revisando sus valores.
-- ===========================================================================

\encoding UTF8


-- ---------------------------------------------------------------------------
-- 1. Leer el archivo como líneas de texto (una columna por renglón)
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS lineas;
CREATE TEMP TABLE lineas (linea text);
\copy lineas FROM 'data/tarjetas_diseno_mes0.csv' WITH (FORMAT text)


-- ---------------------------------------------------------------------------
-- 2. Construir y ejecutar el CREATE TABLE a partir del encabezado
-- ---------------------------------------------------------------------------
-- string_to_array parte el encabezado por comas; unnest ... WITH ORDINALITY lo
-- convierte en filas numeradas; string_agg vuelve a unirlas como
-- "columna text, ..."; \gexec ejecuta el texto resultante como comando.

DROP TABLE IF EXISTS tarjetas_mes0;

SELECT 'CREATE TABLE tarjetas_mes0 ('
       || string_agg(quote_ident(col) || ' text', ', ' ORDER BY pos)
       || ')'
FROM lineas,
     unnest(string_to_array(linea, ',')) WITH ORDINALITY AS t(col, pos)
WHERE linea LIKE 'id_tarjeta,%'
\gexec


-- ---------------------------------------------------------------------------
-- 3. Cargar los datos (todas las columnas como texto)
-- ---------------------------------------------------------------------------
\copy tarjetas_mes0 FROM 'data/tarjetas_diseno_mes0.csv' WITH (FORMAT csv, HEADER true)


-- ---------------------------------------------------------------------------
-- 4. Asignar tipos: entero (bigint), decimal (numeric) o texto
-- ---------------------------------------------------------------------------
-- Para cada columna se cuentan los valores que NO son enteros y los que NO son
-- números. Si no hay ninguno, la columna se convierte; si no, se queda como
-- texto (categorías como sexo, region o tipo_pago).

DO $$
DECLARE
    c         text;
    n_no_ent  bigint;
    n_no_num  bigint;
    cambios   text[] := '{}';
BEGIN
    FOR c IN
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'tarjetas_mes0'
        ORDER BY ordinal_position
    LOOP
        EXECUTE format(
            'SELECT count(*) FROM tarjetas_mes0 WHERE %I !~ ''^-?[0-9]+$''', c)
            INTO n_no_ent;
        EXECUTE format(
            'SELECT count(*) FROM tarjetas_mes0 WHERE %I !~ ''^-?[0-9]+(\.[0-9]+)?([eE][-+]?[0-9]+)?$''', c)
            INTO n_no_num;

        IF n_no_ent = 0 THEN
            cambios := cambios || format('ALTER COLUMN %I TYPE bigint USING %I::bigint', c, c);
        ELSIF n_no_num = 0 THEN
            cambios := cambios || format('ALTER COLUMN %I TYPE numeric USING %I::numeric', c, c);
        END IF;
    END LOOP;

    EXECUTE 'ALTER TABLE tarjetas_mes0 ' || array_to_string(cambios, ', ');
END $$;

ALTER TABLE tarjetas_mes0 ADD PRIMARY KEY (id_tarjeta);
DROP TABLE lineas;


-- ---------------------------------------------------------------------------
-- 5. Verificación: 300,000 filas e identificadores únicos
-- ---------------------------------------------------------------------------
SELECT COUNT(*) AS filas, COUNT(DISTINCT id_tarjeta) AS ids_distintos
FROM tarjetas_mes0;
