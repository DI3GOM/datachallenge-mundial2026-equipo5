"""Paso 10. Turistas en hoteles por ciudad y semana (DataTur, Sectur).

Sirve para medir el "choque de turistas" del Mundial: cuántos turistas llegaron a los
hoteles de cada ciudad cada semana, separando residentes en México de no residentes.

Fuente: Monitoreo hotelero de DataTur, reporte "Ocupación en hoteles y moteles por centro
turístico, corte semanal" (http://monitoreohotelero.sectur.gob.mx/Reportes/Menu.aspx).
El generador de reportes de esa página consulta Ajax.aspx; este script hace la misma
consulta, por tandas de centros turísticos y por año, y guarda las respuestas sin
modificar en data/raw/datatur/. Semanas de lunes a domingo (calendario de DataTur).

Salidas:
  data/raw/datatur/semanal_<año>_lote<k>.html   respuestas tal como las entrega DataTur
  data/clean/datatur_semanal.csv                 centro × semana × indicador (formato largo)

Uso:
  .venv/bin/python code/10_datatur.py            descarga lo que falte y arma el CSV
  .venv/bin/python code/10_datatur.py --rehacer  vuelve a descargar todo
"""
import io
import re
import sys
import time

import pandas as pd
import requests

import config as C

RAW = C.ROOT / "data" / "raw" / "datatur"
URL = "http://monitoreohotelero.sectur.gob.mx/Reportes/Ajax.aspx"
ANIOS = {2023: 52, 2024: 52, 2025: 52, 2026: 47}   # última semana publicada
LOTE = 20
PAUSA = 2  # segundos entre consultas

# El servidor tarda ~10 s por centro y año, así que solo se piden los centros que se usan:
# las sedes (y municipios conurbados de CDMX que DataTur reporta aparte) y las ciudades
# de control del INPC y de PROFECO que existen en DataTur (clave: nombre en DataTur).
CENTROS_ANALISIS = {
    19: "Ciudad de México", 10290: "Naucalpan", 10291: "Tlalnepantla", 10376: "Huixquilucan",
    29: "Guadalajara", 43: "Monterrey",
    1: "Aguascalientes", 3: "Mexicali", 7: "Tijuana", 8: "La Paz", 11: "Campeche", 12: "Saltillo",
    13: "Colima", 16: "Tuxtla Gutiérrez", 17: "Ciudad Juárez", 18: "Chihuahua", 20: "Durango",
    22: "León", 24: "Acapulco", 27: "Pachuca", 33: "Toluca", 35: "Morelia", 38: "Cuernavaca",
    45: "Oaxaca", 47: "Puebla", 48: "Querétaro", 51: "Cancún", 55: "San Luis Potosí",
    56: "Culiacán", 59: "Hermosillo", 62: "Villahermosa", 64: "Reynosa", 65: "Tlaxcala",
    66: "Veracruz-Boca del Río", 68: "Mérida", 69: "Zacatecas", 116: "Celaya", 177: "Chetumal",
    191: "Matamoros", 195: "Tampico", 196: "Apizaco", 205: "Orizaba", 221: "Playa del Carmen",
    228: "Tapachula", 235: "Coatzacoalcos", 10167: "Izúcar de Matamoros",
}
CENTROS = list(CENTROS_ANALISIS)

# Claves de los 160 centros turísticos del formulario (hoteles y moteles), por si se
# quiere ampliar la descarga.
TODOS_LOS_CENTROS = [int(x) for x in (
    "1,2,3,4,5,10287,6,7,72,73,8,9,83,232,11,10286,92,93,15,228,314,16,10387,18,17,275,96,283,"
    "19,89,12,13,14,20,116,21,118,22,10206,268,23,24,10360,25,26,10359,10106,293,299,297,309,27,"
    "130,304,295,10272,296,317,28,29,30,31,316,10180,10376,32,10392,10186,10290,10378,10270,"
    "10269,10083,10291,33,34,10288,35,38,41,10372,40,10043,10385,375,10051,43,305,44,10179,45,"
    "46,360,348,354,239,10165,238,377,10370,10167,10171,47,173,10168,174,236,10279,237,10169,"
    "10170,340,10241,48,49,50,240,51,177,52,53,248,221,244,241,55,10192,56,306,10110,10163,180,"
    "57,59,10377,302,10357,10358,10364,62,191,64,195,196,65,10367,10369,201,235,205,66,67,287,"
    "315,68,284,286,215,10063,69").split(",")]
# Indicadores: cuartos disponibles y ocupados; llegada de turistas, turistas noche y
# porcentaje de ocupación (totales, residentes y no residentes).
INDICADORES = "200,83,87,51,53,89,81,82,88,63,64"
CATEGORIA_TOTAL = "82"


def descargar(anio, ultima, lote, centros, rehacer=False):
    ruta = RAW / f"semanal_{anio}_lote{lote:02d}.html"
    if ruta.exists() and ruta.stat().st_size > 5000 and not rehacer:
        return ruta, False
    datos = {
        "Tarea": "12",
        "Titulo": "Ocupación en hoteles y moteles por centro turístico, corte semanal. Data Tur",
        "tipoReporte": "1", "TipoDeFiltro": "2", "ArregloFiltro": ",".join(map(str, centros)),
        "CTL_ACT_ECONOMICA_KEY": "72111", "CTL_INDICADORES_CATEGORIAS": INDICADORES,
        "CATEGORIAS": CATEGORIA_TOTAL, "coberturaTemporal": "2",
        "Anio": str(anio), "Mes": "", "Semana": f"{anio}|1",
        "Anio2": "", "Mes2": "", "Semana2": f"{anio}|{ultima}", "Temporabilidad": "2",
    }
    encabezados = {"X-Requested-With": "XMLHttpRequest",
                   "Referer": "http://monitoreohotelero.sectur.gob.mx/Reportes/Reportes.aspx"}
    for intento in range(3):
        try:
            r = requests.post(URL, data=datos, headers=encabezados, timeout=300)
            if r.ok and "<table" in r.text:
                ruta.write_bytes(r.content)
                return ruta, True
            print(f"  respuesta inesperada ({r.status_code}, {len(r.content)} bytes)")
        except requests.RequestException as e:
            print(f"  error: {e}")
        time.sleep(10 * (intento + 1))
    raise RuntimeError(f"No se pudo descargar {ruta.name}")


def leer(ruta):
    """Convierte una respuesta HTML en formato largo: centro, semana, indicador, valor."""
    t = pd.read_html(io.StringIO(ruta.read_text(encoding="utf-8", errors="replace")))[0]
    etiqueta = t.iloc[:, 0].astype(str)
    semanas = [c for c in t.columns if str(c).startswith("Semana")]
    filas, centro, indicador = [], None, None
    for i, e in enumerate(etiqueta):
        valores = t.iloc[i][semanas]
        repetida = (t.iloc[i] == e).all()  # filas de encabezado repiten la etiqueta
        if e in ("nan", "Resumen Semana"):
            centro = None if e == "Resumen Semana" else centro
            continue
        if repetida:
            if e.startswith(("Cuartos", "Llegada", "Turistas", "Porcentaje", "Estad", "Densidad")):
                indicador = e
            else:
                centro = e
            continue
        if centro is None or indicador is None or e != "Total categorias":
            continue  # solo filas de datos (se pidió el total de categorías); no notas al pie
        for col, v in valores.items():
            m = re.match(r"Semana (\d+) \((\d{2}/\d{2}/\d{4}) a (\d{2}/\d{2}/\d{4})\)", str(col))
            filas.append({"centro": centro, "indicador": indicador, "categoria": e,
                          "semana": int(m.group(1)), "inicio": m.group(2), "fin": m.group(3),
                          "valor": pd.to_numeric(str(v).replace(",", ""), errors="coerce")})
    df = pd.DataFrame(filas)
    df["anio"] = int(re.search(r"semanal_(\d{4})_", ruta.name).group(1))  # año del calendario de DataTur
    return df


def main():
    rehacer = "--rehacer" in sys.argv
    RAW.mkdir(parents=True, exist_ok=True)
    rutas = []
    for anio, ultima in ANIOS.items():
        for k in range(0, len(CENTROS), LOTE):
            ruta, nueva = descargar(anio, ultima, k // LOTE + 1, CENTROS[k:k + LOTE], rehacer)
            rutas.append(ruta)
            print(f"{ruta.name}: {'descargado' if nueva else 'ya existía'} ({ruta.stat().st_size / 1e3:,.0f} KB)")
            if nueva:
                time.sleep(PAUSA)

    df = pd.concat([leer(r) for r in rutas], ignore_index=True)
    df["inicio"] = pd.to_datetime(df.inicio, format="%d/%m/%Y")
    df["fin"] = pd.to_datetime(df.fin, format="%d/%m/%Y")
    df = df.drop_duplicates(["centro", "indicador", "categoria", "inicio"])
    C.CLEAN.mkdir(parents=True, exist_ok=True)
    df.to_csv(C.CLEAN / "datatur_semanal.csv", index=False)
    print(f"\n{len(df):,} filas; {df.centro.nunique()} centros; {df.indicador.nunique()} indicadores; "
          f"semanas del {df.inicio.min().date()} al {df.fin.max().date()}")
    print(df.groupby("indicador").size().to_string())


if __name__ == "__main__":
    main()
