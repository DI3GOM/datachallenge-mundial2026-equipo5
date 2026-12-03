# Metodología, paso a paso

Este documento explica con calma lo que el reporte ([`reporte/reporte.pdf`](reporte/reporte.pdf)) cuenta en 5 páginas:
- cómo se calculó cada número;
- cómo funciona la regresión;
- cómo sabemos si un resultado puede ser casualidad;
- cómo se lee cada figura y tabla.

Está pensado para alguien que no ha llevado econometría. Cada número viene de un archivo en `output/tables/`, que genera un script de `code/`. Al final hay una tabla que dice de dónde sale cada número del resumen.

## 1. La pregunta y la idea

**Pregunta:** ¿el Mundial subió los precios de lo que se consume con el futbol (comer fuera, transporte, cerveza, botanas, pantallas) en CDMX, Guadalajara y Monterrey?

**El problema:** vemos los precios de las sedes en junio de 2026, *con* Mundial. Nunca vemos cuáles habrían sido *sin* Mundial, y eso es lo que necesitamos para comparar. Comparar contra mayo no basta: los precios suben todos los meses por inflación, impuestos o temporada.

**La idea (diferencia en diferencias):** usar como referencia a las ciudades donde no hubo partidos.
1. Calculamos cuánto cambiaron los precios en las sedes entre "antes" y "durante" el torneo.
2. Calculamos cuánto cambiaron en las otras ciudades en esos mismos periodos.
3. La diferencia entre esos dos cambios es el efecto del Mundial.

Esto funciona si, sin Mundial, los dos grupos se hubieran movido igual. Ese es el supuesto central, y la mayor parte del trabajo consiste en revisarlo.

## 2. Palabras que usamos

| Palabra | Qué significa |
|---|---|
| Sede | Ciudad con partidos: CDMX, Guadalajara o Monterrey |
| Control | Ciudad sin partidos que usamos para comparar (52 en el INPC) |
| INPC | Índice Nacional de Precios al Consumidor, de INEGI. Mide precios en 55 ciudades cada quincena |
| Genérico | Un producto del INPC, por ejemplo "cerveza" o "estacionamiento" |
| Índice | Número que sigue el precio en el tiempo. Si pasa de 100 a 103, el precio subió 3% |
| 1Q, 2Q | Primera quincena (días 1 a 15) y segunda quincena (16 a fin de mes) |
| Base larga | Periodo antes del torneo contra el que comparamos: 1Q ene 2025 a 2Q may 2026 |
| Base corta | Marzo a mayo de 2026 |
| Durante | 1Q jun, 2Q jun y 1Q jul de 2026: las quincenas con los 13 partidos en México |
| Después | 2Q jul a 2Q oct de 2026 |
| β (beta) | El efecto del Mundial durante los partidos, en % |
| γ (gamma) | El efecto después del torneo, en % |
| IC 95% | Intervalo de confianza: el rango de valores del efecto compatibles con los datos |
| p | Qué tan probable es ver un efecto así de grande solo por casualidad, si el Mundial no hubiera hecho nada. Si es menor a 0.05 decimos que es *significativo* |
| Placebo | Una prueba donde el efecto *debería* ser cero. Usamos dos: productos ajenos al futbol (tortilla, detergentes, analgésicos, pañales, consulta médica, mantenimiento de auto) y un "Mundial falso" en 2025 |

## 3. Los productos

La consigna pide productos *complementarios* al futbol (sin hospedaje). Usamos 14 genéricos del INPC, en dos grupos:

| Servicios (8) | Bienes comerciables (6) |
|---|---|
| Comida y bebida fuera de casa: loncherías, fondas y taquerías; restaurantes; pizzas; servicios recreativos y centros nocturnos | Bebidas y botanas: cerveza; refrescos; papas fritas; botanas de cereales |
| Transporte: taxi; estacionamiento; autobús foráneo; transporte aéreo | Equipo para ver o jugar: televisores; artículos deportivos |

"Servicios sin avión" son los mismos 8 menos el transporte aéreo, que es muy volátil.

La lista exacta y sus códigos están en [`code/config.py`](../code/config.py).

¿Por qué separarlos? Un aumento de demanda que dura pocas semanas sube el precio cuando se cumplen tres condiciones:
1. La oferta no puede crecer rápido. Un estacionamiento no tiene más lugares de un día para otro, pero una tienda sí puede resurtir cerveza.
2. El precio se decide en el lugar. La fonda pone su precio; una cadena como Walmart lo fija para toda una región.
3. El comprador compara poco. Un visitante no conoce los precios de la ciudad.

Los servicios cumplen más de estas condiciones que los bienes. Por eso esperamos efecto en servicios y no en bienes.

## 4. La regresión, paso a paso

### 4.1 La variable: y = 100 · ln(índice)

Usamos el logaritmo del índice multiplicado por 100. Así, una diferencia de 1 en y equivale a cerca de 1% en el precio.

Ejemplo: si el índice pasa de 100 a 102, y pasa de 100·ln(100) = 460.52 a 100·ln(102) = 462.50. La diferencia es 1.98, es decir, cerca de 2%.

### 4.2 La ecuación

```
y_cjt = α_cj + δ_jt + β · (Sede_c × Mundial_t) + γ · (Sede_c × Después_t) + ε_cjt
```

Aquí c es la ciudad, j el genérico y t la quincena. Cada parte hace esto:

| Parte | Qué hace | Ejemplo |
|---|---|---|
| α_cj | Un número fijo para cada par ciudad × genérico. Quita las diferencias de **nivel** | El estacionamiento siempre es más caro en CDMX que en Tepic. Eso no es efecto del Mundial |
| δ_jt | Un número para cada par genérico × quincena. Quita lo que le pasa a ese producto **en todo el país** esa quincena | La inflación, el IEPS a refrescos de enero de 2026, las vacaciones de verano |
| Sede_c × Mundial_t | Vale 1 solo en las sedes durante las 3 quincenas de partidos | CDMX en la 2Q jun 2026 → 1; Puebla en la 2Q jun 2026 → 0 |
| β | Cuánto más cambió y en esas celdas. **Es el efecto que buscamos** | β = 1.8 → las sedes subieron 1.8% más que el resto |
| γ | Lo mismo para las quincenas después del torneo | ¿El alza se quedó? |
| ε_cjt | Lo que no explica nada de lo anterior (ruido) | |

Se estima con [`pyfixest`](https://github.com/py-econometrics/pyfixest) en [`code/04_estimacion.py`](../code/04_estimacion.py).

### 4.3 La misma cuenta, sin regresión

Todas las ciudades tienen todos los genéricos en todas las quincenas: el panel está *balanceado*. Por eso β de la regresión es **exactamente** una resta de promedios. El código lo comprueba con un `assert`.

1. Para cada ciudad y genérico: promedio de y durante el torneo menos promedio de y en la base.
2. Para cada ciudad: promedio de lo anterior entre los genéricos del grupo. Cada genérico pesa lo mismo; no usamos las ponderaciones del INPC.
3. β = promedio de las 3 sedes − promedio de las 52 ciudades de control.

**Ejemplo con servicios (base larga):**

| | Cambio de precio, base → torneo |
|---|---|
| CDMX | 4.44% |
| Guadalajara | 6.95% |
| Monterrey | 6.92% |
| Promedio de las 3 sedes | 6.11% |
| Promedio de las 52 ciudades de control | 4.30% |
| **β = 6.11 − 4.30** (sin redondear: 6.106 − 4.302) | **1.80%** |

Los precios de los servicios subieron en todo el país, pero en las sedes subieron 1.8 puntos más. En CDMX el cambio fue casi igual al del resto (4.44 contra 4.30); el efecto viene de Guadalajara y Monterrey.

### 4.4 ¿Por qué diferencia en diferencias y no otro método?

- El torneo llegó a 3 ciudades conocidas, en fechas conocidas, elegidas años antes por FIFA. Eso es justo el caso de diferencia en diferencias.
- Tenemos 52 ciudades sin partidos medidas exactamente igual.
- No hay un umbral (una edad, una distancia, una calificación) que separe a quién le tocó y a quién no, así que una regresión discontinua (RDD) no aplica.
- Efectos fijos solos, sin grupo de control, confundirían el Mundial con todo lo demás que pasó en junio de 2026.

## 5. ¿Puede ser casualidad? (inferencia)

### 5.1 Por qué no usamos el error estándar usual

Lo normal sería calcular un error estándar "agrupado por ciudad". Ese método supone muchas ciudades tratadas, y aquí solo hay 3. Con tan pocas, subestima la incertidumbre: en servicios da p = 0.02, que parecería muy significativo, pero no es confiable (Conley y Taber, 2011; MacKinnon y Webb, 2017). Por eso usamos dos métodos hechos para este caso.

### 5.2 Permutación de Fisher (el p)

1. Hay 55 ciudades. Se pueden formar 26,235 grupos distintos de 3 ciudades.
2. Para cada grupo, fingimos que esas 3 eran las sedes y calculamos β igual que antes.
3. Si el Mundial no hizo nada, nuestras sedes reales son "un grupo más", y su β no debería destacar.
4. **p = fracción de grupos con un β igual o más grande (en valor absoluto) que el real.**

Ejemplo con servicios: 2,545 de los 26,235 grupos dan un β de 1.80 o más (o de −1.80 o menos). Entonces p = 2,545 / 26,235 = 0.097. Un efecto así aparece cerca de 1 de cada 10 veces por pura casualidad, así que no es significativo al 5%.

### 5.3 Intervalo de Conley y Taber (el IC 95%)

1. Tomamos solo las 52 ciudades de control, donde sabemos que no hubo Mundial.
2. Formamos todos los grupos de 3 (22,100) y calculamos su "efecto" falso. Esos números muestran cuánto varía β por puro ruido.
3. En servicios, el 95% de esos efectos falsos queda entre −2.03 y 2.15.
4. El IC es β menos esos extremos: [1.80 − 2.15, 1.80 − (−2.03)] = **[−0.35, 3.83]**.

El p y el IC usan distribuciones un poco distintas: el p incluye a las sedes en la lista de ciudades y el IC no. Por eso a veces no coinciden exactamente. Por ejemplo, un IC puede no tocar el 0 con un p un poco mayor a 0.05.

### 5.4 Una sola sede

Cuando estimamos el efecto de una sola sede, por ejemplo solo Guadalajara, solo hay 53 comparaciones posibles: la sede y las 52 de control. El p es la fracción de esas 53 ciudades con un efecto igual o mayor. Con 53, el p más chico posible es 1/53 ≈ 0.02.

### 5.5 Un tercer chequeo

También calculamos un *wild cluster bootstrap* (WCR-t, 9,999 repeticiones). Con pocas ciudades tratadas suele ser conservador: en servicios da p = 0.14. Está en `tab_did_principal.csv`, columna `p_wild_bootstrap`.

### 5.6 ¿Qué fue significativo y qué no?

Usamos tres etiquetas, como en la tabla de la página 1 del reporte:
- **Sí:** p < 0.05.
- **Casi:** p entre 0.05 y 0.10.
- **No:** p de 0.10 o más.

En las tablas y en la Figura 2 del reporte, los p menores a 0.05 van en negritas. Todos los p de abajo son de la permutación (o de la prueba nacional). **No** contamos los p del error estándar usual, que con 3 sedes no son confiables (sección 5.1).

**Significativos al 5% (todos los de todo el análisis):**

| Resultado | Efecto | p |
|---|---|---|
| Servicios, triple diferencia con base larga | +2.78% | 0.035 |
| Servicios sin avión, triple diferencia con base larga | +1.49% | 0.048 |
| Servicios sin avión, control con las 26 ciudades menos ruidosas | +1.31% | 0.042 |
| Guadalajara, servicios sin avión, base larga | +1.95% | 0.038 |
| Licores en todo el país (PROFECO, 2026 contra 2025, prueba nacional) | −3.73% | 0.013 |

**Casi significativos (p entre 0.05 y 0.10):**
- Servicios, principal: +1.80% (p 0.097).
- Servicios sin avión, principal: +1.10% (p 0.061).
- Servicios con tendencia lineal: +1.85% (p 0.051).
- Monterrey, servicios sin avión: +1.62% (p 0.094).
- Estacionamiento después del torneo (γ): +4.76% (p 0.072).
- "Mundial falso" de 2025 en servicios, base larga: −1.87% (p 0.088). Este es un placebo: que salga casi significativo muestra que en verano las sedes se quedan atrás, y por eso hacemos la triple diferencia.
- Turistas no residentes por cuarto, DataTur: +37% (p 0.065).
- Otras variantes de servicios sin avión: incluir la final (p 0.075) y quitar las ciudades vecinas (p 0.072).
- Complementarios con tendencia lineal (p 0.059).
- Pantallas y audio en Monterrey, PROFECO: +4.5% (p 0.087 o 0.095, según cuántas ciudades de control tienen datos).
- Una quincena suelta en cada estudio de evento, INPC y PROFECO (p 0.086 y 0.092).

**No significativos:** todo lo demás. Esto incluye:
- todo lo que compara contra marzo–mayo de 2026 (base corta), en servicios, por producto y por sede;
- todos los bienes, en el INPC y en PROFECO, en todas las variantes;
- los placebos de producto;
- cada servicio por separado;
- las tiendas cerca del estadio.

**Cuidado con las muchas pruebas.** Hicimos decenas de pruebas. Con p < 0.05, más o menos 1 de cada 20 pruebas sale "significativa" por pura casualidad aunque no haya efecto. Por eso no basamos la conclusión en un solo número, sino en el patrón:
- los servicios suben contra la base larga;
- ese aumento viene de marzo;
- los bienes y los placebos no se mueven.

## 6. El estudio de evento (Figura 1)

En lugar de un solo β, calculamos la misma resta quincena por quincena:

> punto de la quincena t = (sedes − control en t) − (sedes − control en la 2Q de mayo de 2026)

La 2Q de mayo de 2026 es la referencia, así que ahí el punto vale 0.

**Cómo leer un punto:** un −2 en servicios quiere decir que, frente a mayo de 2026, en esa quincena las sedes estaban 2% más baratas que el resto del país.

**De dónde sale β:** β no compara contra mayo, sino contra el promedio de la base. En la figura:
- la línea punteada es el promedio de los puntos de la base (ene 2025–may 2026);
- la línea negra corta es el promedio de las 3 quincenas con partidos;
- β es la distancia entre las dos.

En servicios: β = 0.62 − (−1.18) = 1.80. La figura imprime esa cuenta en cada panel.

**Lo que muestra:** de abril de 2025 a febrero de 2026, los servicios de las sedes estaban abajo de su nivel de mayo. En marzo de 2026 regresaron, y durante los partidos quedaron apenas arriba. Por eso el 1.8% junta dos cosas:
- la subida de marzo;
- un salto chico durante los partidos (0.8% contra marzo–mayo).

**Prueba de tendencias previas:** ¿los puntos de antes del torneo están, en conjunto, lejos de cero? Medimos su tamaño con la raíz del promedio de sus cuadrados y lo comparamos con el de los 26,235 grupos de 3 ciudades. Resultado: p = 0.37 en servicios, 0.39 en bienes y 0.94 en placebos. No hay evidencia de que antes del torneo fueran distintos, aunque con 3 sedes la prueba tiene poco poder.

## 7. Base larga y base corta

El tamaño de β depende de contra qué periodo comparamos:

| Comparación | Servicios | Servicios sin avión |
|---|---|---|
| Base larga (ene 2025–may 2026) | 1.80 (p 0.097) | 1.10 (p 0.06) |
| Base corta (mar–may 2026) | 0.82 (p 0.27) | 0.24 (p 0.56) |
| Solo mayo 2026 | 0.58 (p 0.41) | −0.23 (p 0.46) |

La razón es la subida de marzo (sección 6). La base larga incluye los meses en que las sedes estaban abajo, así que mide esa subida más el salto del torneo. La base corta empieza cuando las sedes ya habían subido, así que solo mide el salto durante los partidos.

¿La subida de marzo fue por el Mundial (negocios que suben precios antes del torneo)? Puede ser, pero los datos no permiten distinguirla de otra causa local. Por eso el reporte da un rango, 0.6% a 2.8%, en lugar de un solo número.

## 8. Pruebas de robustez (Figura 2)

Cada fila de la Figura 2 repite el cálculo cambiando **una sola cosa** respecto a la fila principal (la sombreada). El código está en [`code/07_robustez.py`](../code/07_robustez.py); los resultados, en `output/tables/tab_robustez.csv`.

| Fila | Qué cambia | Para qué |
|---|---|---|
| Base corta / base de un mes | El periodo de comparación | Ver si el resultado depende de la subida de marzo |
| Durante incluye la 2Q jul | Agrega la quincena de la final | El torneo siguió aunque ya sin partidos en México |
| Tendencia lineal | Quita a cada serie su tendencia propia | Por si las sedes ya venían subiendo |
| Control sin vecinas ni frontera norte | Saca ciudades cerca de las sedes y de la frontera | Por si los aficionados se fueron a ciudades vecinas; la frontera tiene IVA distinto |
| Control: 26 ciudades menos ruidosas | Usa solo las ciudades con series estables | Las sedes tienen series muy estables y las ciudades ruidosas inflan el IC |
| Mundial falso en 2025 | Hace el mismo cálculo en junio de 2025, sin torneo | Si da distinto de 0, hay algo propio del verano en las sedes |
| Triple diferencia | Resta al cambio de 2026 el cambio promedio de los mismos meses en 2020–2025 | Quita la temporada de verano propia de las sedes |

**Triple diferencia, con detalle.** Para cada ciudad y genérico:

> cambio de 2026 (base → torneo) − promedio del mismo cambio en 2020, 2021, …, 2025

Luego seguimos como en la sección 4.3. Usamos los mismos años con las dos bases. 2019 queda fuera porque su base larga empezaría en enero de 2018, y 9 ciudades entran al INPC hasta julio de 2018. Si quitamos 2020 (pandemia), el resultado casi no cambia: 2.74% contra 2.78%.

Resultados en servicios:

| Prueba | Servicios | Sin avión | Placebo |
|---|---|---|---|
| Mundial falso 2025, base larga | −1.87 (p 0.09) | −0.50 | −0.82 |
| Mundial falso 2025, base corta | −0.84 (p 0.22) | 0.13 | −1.05 |
| Triple diferencia, base larga | **2.78 (p 0.03)** | **1.49 (p 0.048)** | 0.11 |
| Triple diferencia, base corta | 1.40 (p 0.13) | 0.48 (p 0.28) | 0.60 |

El "Mundial falso" de 2025 con base larga da −1.87: en un verano normal, las sedes se quedan atrás. Por eso la triple diferencia, que descuenta eso, da más que el β principal.

**Dos tipos de placebo:**
- El panel "Placebo" de las Figuras 1 y 2 usa **productos** ajenos al futbol, en 2026.
- Las filas "Mundial falso en 2025" usan los **mismos productos** en un **año** sin torneo.

Los dos deberían dar cerca de 0.

## 9. Heterogeneidad (Tabla 2)

La Tabla 2 repite el cálculo de β:
- para cada servicio por separado;
- para cada sede por separado;
- para tiendas cerca y lejos del estadio (con PROFECO).

Tiene dos columnas de efecto:
- **Contra ene 2025–may 2026:** la base larga, con IC y p.
- **Contra mar–may 2026:** la base corta, que mide solo el salto durante los partidos.

Lo que muestra:
- **Contra la base larga**, lo que más sube es el avión (6.8%, con un IC enorme), estacionamiento (4.0%), autobús foráneo (2.6%) y centros nocturnos (1.9%). Restaurantes, fondas y taxis no suben. Ninguno es significativo por sí solo.
- **Contra la base corta**, todos quedan abajo de 1%, salvo el avión (4.8%).
- **Después del torneo**, estacionamiento sigue 4.8% arriba (γ, p = 0.07). Subió desde marzo y no regresó.
- **Por sede**, servicios sin avión:

  | Sede | Base larga | Base corta |
  |---|---|---|
  | Guadalajara | +1.95% (p 0.04) | +0.47% |
  | Monterrey | +1.62% (p 0.09) | +0.35% |
  | CDMX | −0.28% (p 0.81) | −0.09% |

  Esto cuadra con la teoría: en CDMX, mucho más grande, el mismo número de visitantes pesa menos. Con datos de DataTur, la ocupación hotelera durante el torneo (contra mar–may) subió 5.2 puntos en Guadalajara y 6.0 en Monterrey, y bajó 0.6 en CDMX. No es significativo, pero va en la misma dirección. Detalles en [`turistas.md`](turistas.md).

## 10. PROFECO: la segunda fuente

PROFECO publica el precio en pesos de productos de marca en tiendas concretas ("Quién es Quién en los Precios"). Su ventaja es que podemos seguir **el mismo producto en la misma tienda**. El código está en [`code/06_profeco_estimacion.py`](../code/06_profeco_estimacion.py).

**Quién es sede y quién es control:**
- Sede: tiendas de municipios cuyo centro está a menos de 40 km de un estadio. Se decide por municipio, y no tienda por tienda, para que una coordenada mal capturada no cambie a una tienda de ciudad. Por eso algunas tiendas de las sedes quedan a 41–42 km del estadio.
- Control: tiendas de municipios a más de 100 km de cualquier estadio (29 ciudades con suficientes datos).
- Los municipios entre 40 y 100 km se dejan fuera, por si recibieron parte del efecto.

**El cálculo** (misma idea que la sección 4.3):
1. Para cada par tienda × producto: cambio de 100·ln(precio) entre mayo de 2026 (1Q y 2Q) y el torneo (1Q jun a 1Q jul).
2. A cada cambio le restamos el cambio promedio del **mismo producto** en las tiendas de control. Esto equivale a los efectos fijos tienda × producto y producto × quincena.
3. Promediamos los cambios ajustados de cada ciudad.
4. β = promedio simple de las 3 sedes. γ usa la 2Q de julio, la última quincena con datos.

**Inferencia:** igual que en el INPC. A cada ciudad de control le calculamos su "efecto" como si fuera sede, y usamos los grupos de 3 ciudades de control para el p y el IC.

**Resultado:** bebidas, botanas y comida (cerveza, refrescos, agua, botanas, licores, pollo rostizado) +0.19% (IC −0.44 a 0.75; p 0.54). Pantallas y audio tienen muy pocas tiendas y un IC muy ancho (−2.0 a 2.6), así que la conclusión "no subieron" aplica a bebidas y botanas.

**Una variante con otros pesos:** si en lugar de dar el mismo peso a cada ciudad damos el mismo peso a cada par tienda × producto (una regresión de panel), sale 0.38%. CDMX tiene muchas más tiendas que las otras sedes, así que pesa más. Está en `profeco_regresion_panel.csv`.

**Cerca del estadio:** dentro de las sedes comparamos tiendas a 5 km o menos del estadio o del Fan Fest (57 tiendas) contra las demás. La diferencia es −0.37% (p 0.50). El p sale de cambiar al azar, 4,999 veces, qué tiendas están "cerca" dentro de cada sede. Por eso esta fila no tiene IC.

**Precios por cadena (Figura 3, derecha):** para cada cadena, producto complementario y quincena de 2026 antes del torneo, restamos el precio promedio en tiendas de control al de tiendas de las sedes (en %). Cada barra del histograma cuenta cuántas de esas comparaciones caen en cada rango de 1%. La barra del 0 va de −0.5% a 0.5%.

| Medida | Valor |
|---|---|
| Diferencia mediana sede − control | 0.0% |
| Diferencia media | +0.16% |
| Comparaciones con menos de 1% de diferencia | 35% |
| Combinaciones cadena × producto con el mismo precio (±1%) en todas sus ciudades | 21% |
| Parte de la variación de precios entre tiendas que explica la cadena | 62% |
| Parte que explica la ciudad | 31% |

Esto es consistente con que la cadena fije el precio para una región, no la tienda según la demanda de su colonia. Las barras de los extremos juntan las diferencias de 15% o más.

## 11. Prueba nacional

La diferencia en diferencias no ve un alza que haya pasado en **todo** el país, por ejemplo por ver los partidos de México en casa. Para eso comparamos el cambio de junio–julio de 2026 contra el mismo cambio en 2018–2025 (sin 2020), en los 275 genéricos del INPC. No hay alza nacional en los complementarios: −0.5 puntos en bienes (p 0.22). Detalles en [`prueba_nacional.md`](prueba_nacional.md).

## 12. Qué tan grande tendría que ser el efecto para verlo

Con 3 sedes solo podemos detectar efectos grandes. Una regla común: el efecto que encontraríamos significativo 80% de las veces es cerca de 2.8 × (ancho del IC ÷ 3.92).

| Grupo | Ancho del IC | Efecto mínimo detectable |
|---|---|---|
| INPC, servicios | 4.18 | ~3.0% |
| INPC, servicios sin avión | 2.24 | ~1.6% |
| PROFECO, bebidas y botanas | 1.19 | ~0.85% |

En bienes podemos descartar alzas de más de ~0.8%. En servicios, solo veríamos alzas grandes.

## 13. Cómo leer cada figura y tabla del reporte

| Elemento | Qué es cada cosa |
|---|---|
| **Tabla de la página 1** | Los resultados principales con su efecto, IC 95%, p y si son significativos (Sí / Casi / No; sección 5.6) |
| **Figura 1** | Cada punto: diferencia sede − control en esa quincena, relativa a la 2Q de mayo de 2026. Banda: IC 95%. Franja gris: quincenas con partidos. Línea punteada: promedio de la base. Línea negra corta: promedio durante los partidos. Abajo, la cuenta de β |
| **Tabla 1** | β (durante) y γ (después), con IC y p, para cada grupo. INPC: base larga, 52 ciudades de control, γ de la 2Q jul a la 2Q oct. PROFECO: base mayo, 29 ciudades de control, γ solo en la 2Q jul |
| **Figura 2** | Cada fila es una prueba de robustez (sección 8). Punto: β; línea: IC 95%; número: p. Fila sombreada: la estimación principal |
| **Tabla 2** | Heterogeneidad (sección 9). Dos columnas de efecto: base larga y base corta |
| **Figura 3** | Izquierda: β de PROFECO por grupo de productos, con IC 95%. Derecha: histograma de precio sede − control dentro de la misma cadena (sección 10) |

## 14. De dónde sale cada número del resumen

| Número | Archivo (`output/tables/`) | Script |
|---|---|---|
| Servicios 1.80, IC [−0.35, 3.83], p 0.097; bienes −0.57; placebo 0.10 | `tab_did_principal.csv` | `04_estimacion.py` |
| p de tendencias previas (0.37, 0.39, 0.94) | se imprime al correr el script | `04_estimacion.py` |
| Promedios 0.62 y −1.18 de la Figura 1 | `tab_estudio_evento.csv` | `04_estimacion.py` (los dibuja `09_figuras_reporte.py`) |
| Base corta 0.82; triple diferencia 2.78 y 1.40; sin avión 1.10 y 0.24; Mundial falso −1.87 | `tab_robustez.csv` | `07_robustez.py` |
| Por servicio y por sede, con las dos bases (Guadalajara 1.95, Monterrey 1.62, CDMX −0.28) | `rep_heterogeneidad_servicios.csv` | `09_figuras_reporte.py` |
| γ de estacionamiento 4.76 | `tab_did_por_generico.csv` | `04_estimacion.py` |
| PROFECO 0.19, IC [−0.44, 0.75] | `profeco_did_principal.csv` | `06_profeco_estimacion.py` |
| Cerca del estadio −0.37, p 0.50 | `profeco_heterogeneidad_distancia.csv` | `06_profeco_estimacion.py` |
| Mediana 0.0%, 21%, 62% y 31% | `profeco_eda_precios_uniformes.csv` | `05b_profeco_eda.py` |
| Prueba nacional | `nacional_inpc_grupos.csv` | `08_prueba_nacional.py` |
| Ocupación hotelera por sede | `turistas_vs_precios.csv` | `11_turistas.py` |
| Tabla de significancia de la página 1 y Tablas 1 y 2 del reporte (en LaTeX) | `rep_tabla0_significancia.tex`, `rep_tabla1_resultados.tex`, `rep_tabla2_heterogeneidad.tex` | `09_figuras_reporte.py` |

Para regenerar todo desde cero, sigue los pasos del [`README`](../README.md).
