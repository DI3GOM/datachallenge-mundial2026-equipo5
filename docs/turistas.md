# ¿Llegaron más turistas a las sedes? ¿Explica eso el alza de precios?

Las cifras salen de `code/10_datatur.py` (descarga) y `code/11_turistas.py` (análisis):

```bash
.venv/bin/python code/10_datatur.py    # ~40 min la primera vez; después usa lo ya descargado
.venv/bin/python code/11_turistas.py
```

## Por qué

La diferencia en diferencias mide el efecto de *ser sede durante el torneo*. Para atribuir el alza de precios a los visitantes, primero hay que mostrar que de verdad llegaron más visitantes a las sedes, y cuántos. DataTur permite medirlo por ciudad y por semana, y separar a los turistas que viven en México de los que no.

## Datos

| | |
|---|---|
| **Fuente** | Sectur, DataTur, monitoreo hotelero: reporte "Ocupación en hoteles y moteles por centro turístico, corte semanal" ([generador de reportes](http://monitoreohotelero.sectur.gob.mx/Reportes/Menu.aspx)) |
| **Quién la recaba** | Los hoteles de cada centro turístico reportan cuartos ocupados y huéspedes a Sectur |
| **Unidad** | Centro turístico × semana (de lunes a domingo) |
| **Variables** | Cuartos disponibles y ocupados; llegada de turistas, turistas-noche y ocupación, cada una para residentes en México y no residentes |
| **Cobertura descargada** | 2023 a la semana 47 de 2026, en 44 centros: las 3 sedes, municipios conurbados de CDMX y las ciudades de control del INPC y de PROFECO. Chetumal y Matamoros no tienen datos semanales. |

**Cómo se descarga:**
- `10_datatur.py` hace la misma consulta que el generador de reportes (`Ajax.aspx`), en tandas de 20 centros por año.
- Guarda las respuestas sin modificar en `data/raw/datatur/` (14 MB) y arma `data/clean/datatur_semanal.csv`.
- El servidor es lento: ~3 minutos por tanda.

**Un problema de los datos y cómo se resolvió:**
- En la semana 24 de 2026, justo al empezar el torneo, los cuartos disponibles de Guadalajara saltan 27% (de ~159 mil a ~201 mil por semana). DataTur sumó hoteles a su muestra.
- Con el número bruto de llegadas, Guadalajara parecía recibir 36% más turistas. Era sobre todo el cambio de muestra.
- Por eso el análisis usa **llegadas por cuarto disponible** y **tasa de ocupación**, que no cambian cuando entran hoteles.

## Diseño

Es una triple diferencia, igual a la robustez del INPC:
1. **Cambio en cada ciudad:** para cada ciudad, el cambio entre marzo–mayo y las semanas con partidos (24 a 27: del 8 de junio al 5 de julio).
2. **Contra lo normal:** se resta el promedio del mismo cambio en 2023–2025. Esto descuenta la temporada de verano de cada ciudad.
3. **Contra el control:** sede menos promedio de las ciudades de control.

Detalles:
- Del control se excluyen los municipios conurbados de CDMX y las ciudades vecinas (Toluca, Cuernavaca, Pachuca, Tlaxcala, Saltillo). Quedan 28 ciudades de control con datos completos para todas las semanas y años que se usan.
- El p-valor sale de permutaciones entre ciudades.
- Como prueba de sensibilidad, se usa solo mayo como base.

## Resultados

![Turistas](../output/figures/fig_turistas.png)

| Choque durante el torneo (sede − control, frente a lo normal) | CDMX | Guadalajara | Monterrey | Promedio | p (promedio) |
|---|---|---|---|---|---|
| Turistas no residentes por cuarto | +44% | +30% | +38% | +37% | 0.065 |
| Turistas residentes en México por cuarto | +4% | +10% | +7% | +7% | 0.40 |
| Turistas en total por cuarto | +10% | +11% | +11% | +11% | 0.17 |
| Ocupación hotelera (puntos) | −0.6 | +5.2 | +6.0 | +3.5 | 0.26 |
| *Precio de servicios sin avión (INPC)* | *−0.3%* | *+1.9%* | *+1.6%* | | |

Tablas:
- [`turistas_efecto.csv`](../output/tables/turistas_efecto.csv), que incluye la base "solo mayo"
- [`turistas_vs_precios.csv`](../output/tables/turistas_vs_precios.csv)
- [`turistas_semanal.csv`](../output/tables/turistas_semanal.csv)

## Cómo leerlo

Ninguna cifra de turistas u ocupación es significativa al 5% (en la fila de precios, Guadalajara sí lo es: p = 0.04). El promedio de no residentes es casi significativo (p = 0.065); por sede, los p van de 0.11 a 0.18.

1. **El Mundial sí trajo visitantes, sobre todo extranjeros** (casi significativo).
   - Los turistas no residentes por cuarto subieron ~37% más de lo normal en las sedes.
   - El salto ocurre justo en las semanas de partidos. En Monterrey regresa a lo normal en cuanto termina el torneo.
   - Los residentes en México casi no cambian.
2. **Los precios subieron donde subió la ocupación** (un patrón sugerente, no significativo).
   - En Guadalajara y Monterrey, la ocupación hotelera subió 5–6 puntos más de lo normal, y ahí subieron los precios de servicios (+1.9% y +1.6%).
   - En CDMX llegaron muchos más extranjeros, pero la ocupación total no subió. Es una ciudad enorme, con mucho turismo y viajeros de negocios todo el año, y los visitantes del Mundial parecen haber desplazado a otros huéspedes. Ahí los precios no se movieron.
   - Este patrón apoya que el alza de precios viene de la presión de los visitantes sobre una capacidad fija, y no del entusiasmo de los residentes. CDMX tuvo 4 de los 5 partidos de México y no tuvo alza.
3. **Cautela:**
   - Son 3 ciudades. El patrón es sugerente, no una prueba.
   - Los efectos de ocupación por sede no son significativos por separado (p de 0.21 a 0.32).
   - Con la base "solo mayo", el choque de no residentes se mantiene (+30%, p = 0.17), pero el de ocupación desaparece.
   - El monitoreo solo cuenta huéspedes de hotel. No incluye Airbnb, visitas de un día ni a quienes se quedaron con familiares.

## Cómo se usa en el reporte

- **En los datos (sección b):** se describe como tercera fuente, solo para medir visitantes.
- **En la heterogeneidad (sección f):** el alza de precios aparece donde el choque de visitantes presionó la capacidad (Guadalajara y Monterrey), no donde no la presionó (CDMX). Se aclara que la ocupación no es significativa y que frente a solo mayo desaparece.
- **Nota:** la ocupación hotelera es la métrica del equipo 1. Aquí la usamos solo como medida del choque de visitantes, no como resultado.
