# Data Challenge – Mundial 2026 · Equipo 5

**Microeconometría Aplicada / Inferencia Causal, ITAM.**
Equipo: Diego Méndez, André Herrera, Luis Victoria.

**Métrica asignada:** precios de productos complementarios al futbol, sin contar hospedaje.

**Pregunta:** ¿subieron los precios de los bienes y servicios que se consumen junto
con el futbol en las ciudades sede (CDMX, Guadalajara y Monterrey) durante las
quincenas en que se jugaron partidos del Mundial 2026, comparado con lo que
habría pasado sin el torneo?

**Método:** diferencia en diferencias con estudio de evento. Las ciudades tratadas
son las 3 sedes, el grupo de control son las otras 52 ciudades del INPC y la
unidad de observación es ciudad × producto genérico × quincena.

**Segunda fuente:** precios de PROFECO por tienda y producto. Sirve para confirmar el
resultado de los bienes de tienda y para medir la cercanía al estadio y al Fan Fest.
Ver [Segunda fuente: PROFECO](#segunda-fuente-profeco-quién-es-quién-en-los-precios).

**Cómo encajan las dos bases:** [`docs/datos_y_pregunta.md`](docs/datos_y_pregunta.md) explica qué aporta cada una, qué amenaza al diseño resuelve y qué deja sin responder.

**Metodología paso a paso:** [`docs/metodologia.md`](docs/metodologia.md) explica, sin suponer cursos de econometría, cómo se calcula la regresión, cómo funciona la inferencia por permutación, cómo leer cada figura y tabla del reporte y de qué archivo sale cada número.

## Datos

| | |
|---|---|
| **Fuente** | INEGI, Índice Nacional de Precios al Consumidor (INPC), base 2ª quincena de julio 2018, con la actualización de canasta y ponderadores 2024 |
| **Quién lo recaba** | INEGI levanta precios de una muestra fija de establecimientos en 55 ciudades |
| **Unidad** | Índice de precios de un producto genérico en una ciudad, por quincena |
| **Cobertura** | 55 ciudades × 292 genéricos, de la 1ª quincena de enero 2018 a la última publicada (2ª quincena de octubre 2026 al momento de la descarga) |
| **Consulta en línea** | https://www.inegi.org.mx/app/indicesdeprecios/ → INPC → "Por ciudad" |

**Virtudes:**
- Es oficial, público y se puede replicar sin token.
- Viene cada quincena, lo bastante fino para los partidos en México, que abarcaron unas 4 semanas (11 de junio al 5 de julio).
- Trae 52 ciudades no sede que sirven de control.

**Limitaciones:**
- INEGI toma los precios siempre en los mismos establecimientos de toda la zona metropolitana. No mide los precios junto al estadio, así que un efecto local aparece diluido.
- Es un índice, no un precio en pesos.
- No incluye boletos de partidos.

### Cómo se descarga

`code/01_descarga_inpc.py` usa los mismos servicios que la consulta en línea de INEGI:

1. `https://www.inegi.org.mx/app/api/inp/datos/Estructura/<nodo>` lista las series de cada ciudad. El nodo `112001600060` es "Por ciudad".
2. `https://www.inegi.org.mx/app/indicesdepreciosV2/Exportacion.aspx` exporta las series en CSV.

Los archivos se guardan sin modificar (comprimidos) en `data/raw/inpc_ciudad/`.

### Notas de limpieza

- INEGI pone 0 cuando un genérico no existe en una ciudad (por ejemplo, metro en ciudades sin metro). Esos registros se eliminan.
- "Servicios recreativos y centros nocturnos" es un genérico nuevo de la canasta 2024 y empieza en la 2ª quincena de julio 2024. Los demás de análisis empiezan en 2018.
- Algunos precios cambian poco: en 2025–2026, estacionamiento no se movió en 94% de las quincenas, taxi en 67% y loncherías en 69%. Un efecto en esos genéricos aparecería como un escalón que se queda, no como un pico.
- Los refrescos saltan en todas las ciudades en enero 2026, probablemente por el aumento del IEPS. Es un choque nacional y lo absorben los efectos fijos genérico×quincena.

### Calendario de partidos en México (tratamiento)

Fuentes: [ESPN](https://espndeportes.espn.com/futbol/mundial/nota/_/id/16052541/mundial-2026-partidos-fechas-horarios-jugaran-mexico-monterrey-guadalajara) y [Grupo Animal](https://grupoanimal.mx/deportes/calendario-mundial-2026-partidos-fechas-sedes).
Se jugaron 13 partidos entre el 11 de junio y el 5 de julio de 2026. El detalle está en `code/config.py`.

| Sede | Partidos | De México | 1Q jun | 2Q jun | 1Q jul |
|---|---|---|---|---|---|
| CDMX | 5 | 4 | 1 | 3 | 1 |
| Guadalajara | 4 | 1 | 1 | 3 | 0 |
| Monterrey | 4 | 0 | 1 | 3 | 0 |

### Genéricos de análisis (`code/config.py`)

- **Complementarios.** Se agrupan según la teoría de heterogeneidad:
  - **Bebidas y botanas empacadas** (comerciables): cerveza, refrescos, papas fritas y botanas de cereales.
  - **Comida y bebida fuera de casa** (servicios locales): loncherías y taquerías, restaurantes, pizzas, centros nocturnos.
  - **Transporte:** taxi, estacionamiento, autobús foráneo y transporte aéreo.
  - **Equipo para ver o jugar** (comerciables): televisores y artículos deportivos.
- **Placebo** (no deberían moverse con el Mundial): tortilla, detergentes, analgésicos, pañales, consulta médica y mantenimiento de automóvil.
- **Excluidos por la consigna:** hoteles y servicios turísticos en paquete.

## Análisis exploratorio

[`docs/eda.md`](docs/eda.md) revisa si la base cumple con lo que pide la consigna. Cubre:
- cobertura y celdas faltantes;
- rigidez y ruido de los precios;
- dónde quedan las sedes en volatilidad;
- un placebo por año (2018–2026) que muestra la estacionalidad propia de las sedes;
- la brecha de largo plazo entre sedes y no sedes.

Las cifras y gráficas salen de `code/03b_eda.py`.

## Estimación (`code/04_estimacion.py`)

Ecuación, con y = 100 · ln(índice) del genérico j en la ciudad c en la quincena t:

```
y_cjt = α_cj + δ_jt + β · Sede_c · Mundial_t + γ · Sede_c · Después_t + ε_cjt
```

- **α_cj:** efecto fijo ciudad × genérico.
- **δ_jt:** efecto fijo genérico × quincena. Absorbe los choques nacionales de cada producto: inflación, IEPS, estacionalidad y vacaciones.
- **β:** efecto en las 3 quincenas con partidos.
- **γ:** efecto en las quincenas posteriores (2Q jul–2Q oct 2026).
- **Ventana:** 1Q ene 2025 a la última quincena publicada. El periodo de comparación es 1Q ene 2025–2Q may 2026.
- **Estudio de evento:** reemplaza β y γ por un coeficiente por quincena relativa al inicio del Mundial. La referencia es 2Q may 2026.

**Inferencia.** Con solo 3 ciudades tratadas, el error estándar agrupado por ciudad no es confiable (Conley y Taber, 2011; MacKinnon y Webb, 2017). Se reporta, pero las conclusiones se basan en:
1. **Permutación exacta de Fisher.** Se asigna "sede" a cada una de las C(55,3) = 26,235 tripletas de ciudades.
2. **Intervalos al 95% de Conley y Taber.** Usan las C(52,3) = 22,100 tripletas de ciudades de control.
3. **Wild cluster bootstrap restringido** (WCR-t). Repite la estimación 9,999 veces cambiando al azar el signo de los residuos de cada ciudad (pesos de Rademacher). Con pocas tratadas suele ser conservador.

El panel está balanceado, así que β de la regresión es exactamente la diferencia en diferencias de promedios por ciudad. El script lo verifica y por eso la permutación puede ser exacta.

**Salidas:**
- `output/tables/tab_did_principal.csv`: por grupo (complementarios, servicios, bienes comerciables, placebo) y por sede.
- `output/tables/tab_did_por_generico.csv`
- `output/tables/tab_estudio_evento.csv`
- `output/figures/fig_estudio_evento.png`
- `output/figures/fig_efectos_por_generico.png`

## Robustez (`code/07_robustez.py`)

Se prueban 10 variantes del diseño, cada una cambiando una sola cosa:
- base de comparación corta o de un mes;
- la final dentro de "durante";
- tendencias lineales por ciudad×genérico;
- control sin ciudades vecinas ni fronterizas;
- control con las ciudades menos ruidosas;
- placebo con un Mundial falso en 2025;
- triple diferencia contra años anteriores.

**Resultados:**
- Los servicios dan entre +0.6% y +2.8% según la base de comparación. Contra la base larga (ene 2025–may 2026) el efecto es más grande y casi significativo; contra mar–may 2026 es chico (0.8%, p = 0.27) y casi todo viene del avión (sin avión, 0.2%). La razón: los servicios de las sedes subieron desde marzo de 2026, antes del torneo.
- La triple diferencia contra 2020–2025 da **+2.8% (IC 95%: 0.2 a 5.3; p = 0.03)** con la base larga y 1.4% (p = 0.13) con la base corta, con el placebo en cero. Quita la estacionalidad y la tendencia propias de las sedes.
- Bienes comerciables y placebos no se mueven en ninguna variante.

Detalle e interpretación en [`docs/robustez.md`](docs/robustez.md).

**Salidas:**
- `output/tables/tab_robustez.csv`
- `output/figures/fig_robustez.png`

## Prueba nacional (`code/08_prueba_nacional.py`)

La diferencia en diferencias no ve un efecto que haya ocurrido en todo el país. Esta prueba lo busca:
- **INPC:** compara el cambio de precios de mar–may a jun–1Q jul de 2026 contra el de 2018–2025 sin 2020 (COVID), genérico por genérico, en 275 genéricos.
- **PROFECO:** compara 2026 contra 2025 en todas las tiendas.

**Resultado:**
- No hubo alza nacional en los complementarios (bienes comerciables −0.5 pp frente a su temporada normal, p = 0.22).
- Los licores bajan ~3% en las dos bases. Es un hallazgo exploratorio, posiblemente por promociones.

Detalle en [`docs/prueba_nacional.md`](docs/prueba_nacional.md).

**Salidas:**
- `output/tables/nacional_*.csv`
- `output/figures/fig_nacional.png`

## Choque de turistas: DataTur (`code/10_datatur.py` y `code/11_turistas.py`)

Para saber si el alza de precios viene de los visitantes, medimos cuántos turistas más de
lo normal llegaron a los hoteles de cada sede, por semana, con el monitoreo hotelero de
Sectur ([DataTur](http://monitoreohotelero.sectur.gob.mx/Reportes/Menu.aspx), reporte
"Ocupación en hoteles y moteles por centro turístico, corte semanal").

**Datos:** 44 centros turísticos, de 2023 a la semana 47 de 2026, con llegada de turistas y
ocupación separadas en residentes en México y no residentes.
- `10_datatur.py` hace la misma consulta que el generador de reportes del sitio y guarda las respuestas sin modificar en `data/raw/datatur/`.
- Tarda ~40 minutos la primera vez.

**Resultado:**
- Durante las semanas de partidos, los turistas **no residentes** por cuarto disponible subieron ~37% más de lo normal en las sedes (p = 0.065, casi significativo); los residentes en México, ~7% (no significativo).
- Frente a marzo–mayo, la ocupación hotelera subió 5–6 puntos en Guadalajara y Monterrey, donde subieron los precios de servicios, y no en CDMX, donde no subieron. No es significativa (p de 0.21 a 0.32) y frente a solo mayo desaparece, así que es un patrón sugerente, no una prueba.

Detalle y advertencias en [`docs/turistas.md`](docs/turistas.md).

**Salidas:**
- `output/tables/turistas_*.csv`
- `output/figures/fig_turistas.png`

## Segunda fuente: PROFECO, "Quién es Quién en los Precios"

| | |
|---|---|
| **Fuente** | PROFECO, programa "Quién es Quién en los Precios", datos abiertos ([2025](https://www.datos.gob.mx/dataset/programa_quien_es_quien_precios_2025), [2026](https://www.datos.gob.mx/dataset/programa_quien_es_quien_precios_2026)) |
| **Quién lo recaba** | Personal de PROFECO registra precios en supermercados, tiendas de conveniencia, departamentales y mercados |
| **Unidad** | Precio en pesos de un producto (marca y presentación) en una tienda; trae las coordenadas de la tienda |
| **Cobertura** | Archivos quincenales de ene–nov 2025 y de 2026: ene, 2Q feb, may, jun y jul (PROFECO no publicó los demás meses de 2026) |

**Resultado:** cerveza, refrescos, agua, botanas, licores y pollo rostizado subieron
+0.19% en las sedes frente al resto del país (IC 95%: −0.44 a +0.75). Los placebos dan
+0.22%. Tampoco suben más en las tiendas cerca del estadio o del Fan Fest. Confirma que los
bienes de tienda no se movieron, igual que en el INPC.

Las mismas pruebas de robustez que con el INPC (14 variantes) dan lo mismo. El análisis
exploratorio muestra por qué: dentro de la misma cadena y producto, las sedes no son más
caras que el resto del país (diferencia mediana 0.0%). La cadena explica 62% de la
dispersión del precio entre tiendas; la ciudad, 31%.

Detalle en [`docs/profeco.md`](docs/profeco.md) (estimación y robustez) y
[`docs/profeco_eda.md`](docs/profeco_eda.md) (análisis exploratorio).

**Datos crudos en el repositorio.** Los 24 archivos quincenales que se usan están en
`data/raw/profeco/`, tal como los publica PROFECO pero comprimidos con gzip (`.csv.gz`,
~13 MB cada uno; sin comprimir pesan ~165 MB, más que el límite de GitHub).
`05_profeco_limpieza.py` los lee así, sin descomprimirlos. Los datos son abiertos
(datos.gob.mx) y se redistribuyen citando a PROFECO como fuente.

**Cómo se descargan de la fuente original.** El servidor de datos abiertos rechaza descargas automáticas, así que los CSV se bajan a mano:
1. Abran las dos páginas de arriba y den clic en "Descargar" en cada quincena. Son ~165 MB por archivo.
2. Muevan los archivos a `data/raw/profeco/`, sin cambiarles el nombre. Basta con las 24 quincenas de `config.PROFECO_ARCHIVOS`; el script ignora cualquier otro archivo y, si hay un `.csv` y un `.csv.gz` de la misma quincena, usa el comprimido.

Quedan fuera 7 archivos de 2025 que el servidor cortaba a la mitad (la lista está en `code/config.py`); ninguno entra en el diseño principal.

Los productos de análisis ya filtrados también están en el repositorio:
- `data/clean/profeco_precios.parquet` (4 MB)
- `data/clean/profeco_tiendas.csv`
- `data/clean/profeco_productos.csv`

**Salidas** (`code/05_profeco_limpieza.py`, `code/05b_profeco_eda.py` y `code/06_profeco_estimacion.py`):
- `output/tables/profeco_eda_*.csv` y `output/figures/eda_profeco_*.png` (análisis exploratorio)
- `output/figures/fig_profeco_robustez.png`
- `output/tables/profeco_did_principal.csv`
- `output/tables/profeco_did_por_grupo.csv`
- `output/tables/profeco_robustez.csv`
- `output/tables/profeco_heterogeneidad_distancia.csv`
- `output/tables/profeco_estudio_evento.csv`
- `output/tables/profeco_regresion_panel.csv`
- `output/tables/profeco_cobertura.csv`
- `output/figures/fig_profeco_estudio_evento.png`
- `output/figures/fig_profeco_por_grupo.png`

## Estructura del repositorio

```
code/
  config.py               rutas, sedes, calendario, genéricos (todo se cambia aquí)
  01_descarga_inpc.py     descarga INEGI → data/raw/inpc_ciudad/
  02_limpieza.py          arma el panel → data/clean/
  03_descriptivos.py      primera gráfica y DiD simple → output/
  03b_eda.py              análisis exploratorio (ver docs/eda.md) → output/
  04_estimacion.py        DiD con efectos fijos, estudio de evento e inferencia → output/
  05_profeco_limpieza.py  filtra los CSV de PROFECO → data/clean/profeco_*
  05b_profeco_eda.py      análisis exploratorio de PROFECO (ver docs/profeco_eda.md) → output/
  06_profeco_estimacion.py DiD por tienda×producto, robustez y cercanía al estadio → output/
  07_robustez.py          pruebas de robustez de la estimación con el INPC → output/
  08_prueba_nacional.py   ¿subieron los complementarios en todo el país? (INPC y PROFECO) → output/
  09_figuras_reporte.py   figuras compactas (INPC y PROFECO) y tablas del reporte en LaTeX → output/
  10_datatur.py           descarga turistas en hoteles por ciudad y semana (DataTur) → data/
  11_turistas.py          choque de turistas en las sedes y relación con los precios → output/
data/
  raw/inpc_ciudad/        catálogo de series y un CSV.gz por ciudad (tal como lo entrega INEGI)
  raw/profeco/            CSV completos de PROFECO, comprimidos (.csv.gz), uno por quincena
  raw/datatur/            respuestas del monitoreo hotelero de DataTur, sin modificar
  clean/                  inpc_ciudad_generico.parquet (todo), inpc_analisis.csv (selección)
                          profeco_precios.parquet, profeco_tiendas.csv, profeco_productos.csv
                          y datatur_semanal.csv
output/
  figures/  tables/
docs/                     metodologia.md (paso a paso), datos_y_pregunta.md (cómo encajan las dos bases), eda.md, robustez.md,
                          profeco_eda.md, profeco.md, prueba_nacional.md, turistas.md
  reporte/                reporte.tex y reporte.pdf (el reporte de 5 páginas)
```

## Cómo replicar

Requiere Python 3.12 y [uv](https://docs.astral.sh/uv/) (o `pip`).

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python code/01_descarga_inpc.py   # ~10 min; descarga solo lo que falte
.venv/bin/python code/02_limpieza.py
.venv/bin/python code/03_descriptivos.py
.venv/bin/python code/03b_eda.py
.venv/bin/python code/04_estimacion.py      # ~5 s
.venv/bin/python code/07_robustez.py        # ~1 s; usa la tabla de volatilidad de 03b_eda.py
# PROFECO: usa los CSV comprimidos de data/raw/profeco/
.venv/bin/python code/05_profeco_limpieza.py   # ~1 min
.venv/bin/python code/05b_profeco_eda.py       # ~15 s
.venv/bin/python code/06_profeco_estimacion.py # ~15 s; usa la tabla de volatilidad de 05b
.venv/bin/python code/08_prueba_nacional.py    # ~3 s; usa el panel del INPC y el de PROFECO
.venv/bin/python code/09_figuras_reporte.py    # figuras y tablas del reporte (después de 04–08)
.venv/bin/python code/10_datatur.py            # ~40 min la primera vez (servidor lento)
.venv/bin/python code/11_turistas.py           # usa también el panel del INPC
```

Las tres tablas del reporte (`output/tables/rep_tabla0_significancia.tex`, `rep_tabla1_resultados.tex` y
`rep_tabla2_heterogeneidad.tex`) las escribe `09_figuras_reporte.py` a partir de los CSV de
resultados, y `reporte.tex` las incluye con `\input`; no se editan a mano. El reporte se compila
con [Tectonic](https://tectonic-typesetting.github.io/) (o cualquier distribución de LaTeX con
XeLaTeX):

```bash
cd docs/reporte && tectonic -X compile reporte.tex
```

`05b` y `06` corren sin los CSV completos, porque usan los archivos filtrados de `data/clean/`.

Para volver a bajar todo desde INEGI (por ejemplo, para agregar quincenas nuevas), usen
`01_descarga_inpc.py --rehacer`.

## Estado del proyecto

Todo lo que aparece en el reporte (`docs/reporte/reporte.pdf`) se replica con los scripts de `code/`:
- estimación principal y estudio de evento (`04`);
- análisis exploratorio (`03b`, `05b`);
- robustez (`07` y `06`);
- segunda fuente PROFECO (`05`, `06`);
- prueba nacional (`08`);
- figuras y tablas del reporte (`09`).

El análisis de turistas con DataTur (`10`, `11`) está completo en el repositorio; el reporte describe la fuente en la sección (b) y cita la ocupación hotelera por sede en la (f).

**Extensiones posibles que no se hicieron:**
- usar los ponderadores del INPC 2024 para traducir el efecto a gasto de los hogares;
- agregar a la estimación principal otros genéricos complementarios que ya están descargados (tequila, otros licores, agua embotellada, pollos rostizados, televisión de paga), que hoy solo se usan en la prueba nacional.

## Uso de IA

Usamos Claude (Anthropic), a través de Claude Code, para:
- ubicar las fuentes de datos (INEGI, PROFECO y DataTur);
- escribir el código en Python de descarga, limpieza, estimación, tablas y gráficas;
- proponer el diseño y las pruebas de robustez;
- redactar un primer borrador del reporte y revisarlo (cumplimiento de la consigna, claridad y consistencia de las cifras).

El equipo dirigió y revisó el trabajo y decidió qué correcciones aplicar. Las tablas del reporte se generan desde el código, no a mano.
