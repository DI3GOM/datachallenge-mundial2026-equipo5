"""Paso 11. ¿Cuántos turistas más llegaron a las sedes? ¿Explica eso el alza de precios?

Usa la llegada de turistas a hoteles por ciudad y semana (DataTur, 10_datatur.py) para
medir el choque de visitantes del Mundial, y lo compara con el alza de precios de
servicios de cada sede (INPC).

Diseño (triple diferencia, igual que la robustez del INPC):
  Δ_c,Y  = media de 100·ln(llegadas) en las semanas con partidos (24 a 27: 8 jun–5 jul)
           − media en marzo–mayo (semanas 10 a 22), para la ciudad c y el año Y.
  θ_c    = Δ_c,2026 − promedio de Δ_c en 2023–2025: cuánto más de lo normal para esa época.
  Efecto de una sede = θ_sede − promedio de θ en las ciudades de control.
Así se descuenta la temporada de verano de cada ciudad (las playas se llenan en julio)
y lo que haya pasado en todo el país en 2026.

Ciudades: sedes = Ciudad de México, Guadalajara y Monterrey (centros turísticos de
DataTur). Se excluyen del control los municipios conurbados de CDMX y las ciudades
vecinas a una sede (Toluca, Cuernavaca, Pachuca, Tlaxcala, Saltillo).

Inferencia: permutación. Para cada sede, su efecto se compara con el de cada ciudad de
control calculado igual; para el promedio de las sedes, con todas las tripletas.

Salidas:
  output/tables/turistas_efecto.csv      efecto por sede y en promedio, por indicador
  output/tables/turistas_vs_precios.csv  choque de turistas y alza de precios por sede
  output/tables/turistas_semanal.csv     brecha semanal sede − control en 2026
  output/figures/fig_turistas.png

Uso:  .venv/bin/python code/11_turistas.py   (después de 10_datatur.py y 04_estimacion.py)
"""
import importlib
import itertools

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config as C  # noqa: E402

SEDES = {"Ciudad de México": "CDMX", "Guadalajara": "Guadalajara", "Monterrey": "Monterrey"}
EXCLUIDAS = ["Naucalpan", "Tlalnepantla", "Huixquilucan",            # conurbados de CDMX
             "Toluca", "Cuernavaca", "Pachuca", "Tlaxcala", "Saltillo"]  # vecinas
SEM_MUNDIAL = [24, 25, 26, 27]          # 8 jun – 5 jul 2026 (partidos del 11 jun al 5 jul)
SEM_ANTES = list(range(10, 23))         # marzo–mayo
ANIOS_REF = [2023, 2024, 2025]
# Las llegadas se dividen entre los cuartos disponibles: DataTur cambia el número de
# hoteles que reporta en cada ciudad (en Guadalajara sube 27% justo en la semana 24 de
# 2026), y el conteo bruto de llegadas subiría solo por eso.
INDICADORES = {
    "Llegadas de turistas": "Turistas por cuarto disponible (total)",
    "Llegadas de turistas residentes": "Turistas por cuarto: residentes en México",
    "Llegadas de turistas no residentes": "Turistas por cuarto: no residentes",
    "Porcentaje de ocupación": "Ocupación hotelera (puntos porcentuales)",
}
COLORES = {"CDMX": "#8a8984", "Guadalajara": "#2a78d6", "Monterrey": "#eb6834"}
TEXTO, TEXTO2 = "#0b0b0b", "#52514e"


def cargar():
    """Formato largo con y = 100·ln(llegadas / cuartos disponibles), o la ocupación en %."""
    d = pd.read_csv(C.CLEAN / "datatur_semanal.csv")
    d = d[~d.centro.isin(EXCLUIDAS)]
    w = d.pivot_table(index=["centro", "anio", "semana"], columns="indicador", values="valor")
    cuartos = w["Cuartos disponibles"].where(w["Cuartos disponibles"] > 0)
    partes = []
    for ind in INDICADORES:
        if ind == "Porcentaje de ocupación":
            y = w[ind]
        else:
            y = 100 * np.log((w[ind] / cuartos).where(w[ind] > 0))
        partes.append(y.rename("y").reset_index().assign(indicador=ind))
    return pd.concat(partes, ignore_index=True).dropna(subset=["y"])


def theta(d, indicador, antes=SEM_ANTES, mundial=SEM_MUNDIAL):
    """θ_c: cambio antes → Mundial en 2026 menos el promedio del mismo cambio en 2023–2025."""
    x = d[d.indicador == indicador]
    m = x.pivot_table(index=["centro", "anio"], columns="semana", values="y")
    delta = (m[mundial].mean(axis=1, skipna=False) - m[antes].mean(axis=1)).unstack("anio")
    t = delta[2026] - delta[ANIOS_REF].mean(axis=1, skipna=False)
    return t.dropna()


def inferir(t):
    """Efecto por sede y promedio, con p por permutación entre ciudades."""
    sedes = [c for c in SEDES if c in t.index]
    ctrl = t.drop(sedes)
    filas = []
    for c in sedes:
        b = t[c] - ctrl.mean()
        nulos = np.array([ctrl[k] - ctrl.drop(k).mean() for k in ctrl.index])
        filas.append({"sede": SEDES[c], "efecto": b, "p": float(np.mean(np.abs(nulos) >= abs(b)))})
    pool = t[sedes + list(ctrl.index)].to_numpy()
    obs = t[sedes].mean() - ctrl.mean()
    combos = np.array(list(itertools.combinations(range(len(pool)), len(sedes))), dtype=int)
    medias = pool[combos].mean(axis=1)
    resto = (pool.sum() - pool[combos].sum(axis=1)) / (len(pool) - len(sedes))
    p = float(np.mean(np.abs(medias - resto) >= abs(obs) - 1e-9))
    filas.append({"sede": "Promedio de las 3 sedes", "efecto": obs, "p": p})
    return pd.DataFrame(filas), len(ctrl)


def brecha_semanal(d, indicador):
    """Por semana de 2026: (y_2026 − promedio 2023–2025 de la misma semana), sede − control,
    centrado en marzo–mayo."""
    x = d[d.indicador == indicador]
    m = x.pivot_table(index=["centro", "semana"], columns="anio", values="y")
    g = (m[2026] - m[ANIOS_REF].mean(axis=1, skipna=False)).unstack("semana")
    ctrl = g.drop([c for c in SEDES if c in g.index]).mean()
    filas = []
    for c, corto in SEDES.items():
        if c not in g.index:
            continue
        b = g.loc[c] - ctrl
        b = b - b[SEM_ANTES].mean()
        filas += [{"sede": corto, "indicador": indicador, "semana": s, "brecha": v} for s, v in b.items()]
    return pd.DataFrame(filas)


def precios_por_sede():
    """Alza de precios de servicios (sin transporte aéreo) por sede, del INPC (04_estimacion.py)."""
    est = importlib.import_module("04_estimacion")
    df = est.cargar()
    ciudades = sorted(df.ciudad.unique())
    perm = est.Permutaciones(ciudades)
    codigos = [g for g in est.GRUPOS["Servicios"] if g != "227"]
    delta = est.contraste(df, codigos, "durante", ciudades)
    filas = []
    for ciudad, corto in C.SEDES.items():
        b, p, _, _ = perm.inferir_una_sede(delta, ciudad)
        filas.append({"sede": corto, "precio_servicios_sin_avion": b, "p_precio": p})
    return pd.DataFrame(filas)


def fig_turistas(sem):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    for ax, ind in zip(axes, ["Llegadas de turistas residentes", "Llegadas de turistas no residentes"]):
        s = sem[sem.indicador == ind]
        ax.axvspan(23.5, 27.5, color="#e8e7e3", lw=0)
        ax.axhline(0, color="#8a8984", lw=0.8)
        for sede, color in COLORES.items():
            g = s[s.sede == sede].sort_values("semana")
            ax.plot(g.semana, g.brecha, color=color, lw=1.4, label=sede)
        ax.set_title(INDICADORES[ind], loc="left", fontsize=10, color=TEXTO)
        ax.set_xlabel("Semana de 2026 (24–27: 8 jun – 5 jul)", fontsize=8.5, color=TEXTO2)
        for lado in ["top", "right"]:
            ax.spines[lado].set_visible(False)
        for lado in ["left", "bottom"]:
            ax.spines[lado].set_color("#c3c2b7")
        ax.tick_params(colors=TEXTO2, labelsize=8.5)
        ax.grid(axis="y", color="#ecebe7", lw=0.8)
    axes[0].set_ylabel("% vs. lo normal, sede − control", fontsize=8.5, color=TEXTO2)
    axes[0].legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.suptitle("Turistas en hoteles por cuarto disponible (DataTur): cuánto más de lo normal llegó a cada sede\n"
                 "2026 menos el promedio de la misma semana en 2023–2025, sede menos ciudades de control,"
                 " centrado en mar–may", x=0.01, ha="left", fontsize=10.5, color=TEXTO)
    fig.tight_layout()
    fig.savefig(C.FIG / "fig_turistas.png", dpi=200)
    plt.close(fig)


def main():
    d = cargar()
    print(f"DataTur: {d.centro.nunique()} centros, años {sorted(d.anio.unique())}")
    efectos, n_ctrl = [], None
    for ind, nombre in INDICADORES.items():
        for etiqueta, antes in [("mar–may", SEM_ANTES), ("solo mayo", list(range(19, 23)))]:
            t = theta(d, ind, antes=antes)
            tab, n_ctrl = inferir(t)
            efectos.append(tab.assign(indicador=nombre, base=etiqueta, ciudades_control=n_ctrl))
    efectos = pd.concat(efectos, ignore_index=True)
    efectos.round(4).to_csv(C.TAB / "turistas_efecto.csv", index=False)
    print("\nChoque de turistas (%, 2026 vs. lo normal, sede − control):\n",
          efectos.pivot_table(index=["indicador", "base"], columns="sede", values="efecto").round(1).to_string())
    print("\np-valores:\n", efectos.pivot_table(index=["indicador", "base"], columns="sede", values="p").round(2).to_string())

    sem = pd.concat([brecha_semanal(d, ind) for ind in INDICADORES], ignore_index=True)
    sem.round(3).to_csv(C.TAB / "turistas_semanal.csv", index=False)
    fig_turistas(sem)

    principal = efectos[efectos.base == "mar–may"].pivot_table(index="sede", columns="indicador", values="efecto")
    comp = precios_por_sede().set_index("sede").join(principal)
    comp.round(3).to_csv(C.TAB / "turistas_vs_precios.csv")
    print("\nTuristas y precios por sede:\n", comp.round(2).to_string())


if __name__ == "__main__":
    main()
