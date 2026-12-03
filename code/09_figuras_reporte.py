"""Paso 9. Figuras y tablas del reporte (docs/reporte/reporte.tex, máximo 5 páginas).

Lee las tablas que ya generaron los scripts 04 a 08 y escribe
  - una versión compacta del estudio de evento, con la cuenta de β en cada panel,
  - la figura de PROFECO, y
  - las tres tablas del reporte en LaTeX (Tabla 0 de la página 1, Tablas 1 y 2), que
    reporte.tex incluye con \\input.
Dos cosas se recalculan: la Tabla 2 (efectos de los servicios con la base corta y por sede,
con las mismas funciones de 04_estimacion.py y 07_robustez.py; comprueba que la base larga
reproduce 04) y la figura de PROFECO (desde el parquet, con las funciones de
05b_profeco_eda.py). Así las cifras del reporte salen directamente del código.

Salidas:
  output/figures/rep_estudio_evento.png   estudio de evento del INPC en una fila
  output/figures/rep_profeco.png          PROFECO: efecto por grupo y precios dentro de la cadena
  output/tables/rep_tabla0_significancia.tex  página 1: qué fue significativo y qué no
  output/tables/rep_tabla1_resultados.tex  Tabla 1: efecto principal (INPC y PROFECO)
  output/tables/rep_tabla2_heterogeneidad.tex  Tabla 2: heterogeneidad
  output/tables/rep_heterogeneidad_servicios.csv  los números de la Tabla 2 (servicios)

Uso:  .venv/bin/python code/09_figuras_reporte.py
      (después de 04_estimacion.py, 05b_profeco_eda.py, 06_profeco_estimacion.py,
      07_robustez.py y 08_prueba_nacional.py)
"""
import importlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config as C  # noqa: E402

AZUL, NARANJA, GRIS, TEXTO, TEXTO2 = "#2a78d6", "#eb6834", "#8a8984", "#0b0b0b", "#52514e"
FRANJA = "#e8e7e3"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


# --- Figura ---------------------------------------------------------------------------
def estilo(ax):
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
    for lado in ["left", "bottom"]:
        ax.spines[lado].set_color("#c3c2b7")
    ax.tick_params(colors=TEXTO2, labelsize=8)
    ax.grid(axis="y", color="#ecebe7", lw=0.8)
    ax.set_axisbelow(True)


def fig_estudio_evento():
    ev = pd.read_csv(C.TAB / "tab_estudio_evento.csv", parse_dates=["fecha"])
    paneles = [("Servicios", "Servicios: comida fuera de casa\ny transporte", AZUL),
               ("Bienes comerciables", "Bienes comerciables: bebidas,\nbotanas, TV y artículos deportivos", NARANJA),
               ("Placebo", "Placebo: genéricos sin relación\ncon el futbol", GRIS)]
    fig, axes = plt.subplots(1, 3, figsize=(8.8, 2.9), sharey=True)
    for ax, (grupo, titulo, color) in zip(axes, paneles):
        e = ev[ev.grupo == grupo].sort_values("k")
        ax.axvspan(pd.Timestamp("2026-06-01"), pd.Timestamp("2026-07-15"), color=FRANJA, lw=0)
        ax.axhline(0, color=GRIS, lw=0.8)
        ax.fill_between(e.fecha, e.ic95_inf, e.ic95_sup, color=color, alpha=0.16, lw=0)
        ax.plot(e.fecha, e.beta, color=color, lw=1.3)
        ax.scatter(e.fecha, e.beta, s=9, color=color, zorder=3, edgecolor="white", linewidth=0.4)
        # β = promedio durante los partidos − promedio de la base (ene 2025–may 2026).
        base = e[(e.fecha >= "2025-01-01") & (e.fecha < "2026-06-01")]
        dur = e[(e.fecha >= "2026-06-01") & (e.fecha < "2026-07-15")]
        ax.hlines(base.beta.mean(), base.fecha.min(), base.fecha.max(), color=TEXTO, lw=1, ls="--")
        ax.hlines(dur.beta.mean(), dur.fecha.min(), dur.fecha.max(), color=TEXTO, lw=1.6)
        def f(x):  # signo menos tipográfico; paréntesis solo si el número es negativo
            return f"({x:.2f})".replace("-", "−") if x < 0 else f"{x:.2f}"
        ax.text(0.02, 0.04, f"β = {f(dur.beta.mean())} − {f(base.beta.mean())} = "
                f"{f(dur.beta.mean() - base.beta.mean()).strip('()')}", transform=ax.transAxes,
                fontsize=7.5, color=TEXTO)
        ax.set_title(titulo, loc="left", fontsize=9, color=TEXTO)
        ticks = pd.to_datetime(["2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01"])
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{MESES[d.month - 1]} {d:%y}" for d in ticks])
        estilo(ax)
    axes[0].set_ylabel("% vs. 2Q may 2026", fontsize=8, color=TEXTO2)
    for ax in axes:
        ax.annotate("Mundial", (pd.Timestamp("2026-06-03"), 1), xycoords=("data", "axes fraction"),
                    fontsize=7.5, color=TEXTO2, va="top", ha="right", rotation=90)
    fig.tight_layout(w_pad=1.2)
    fig.savefig(C.FIG / "rep_estudio_evento.png", dpi=250)
    plt.close(fig)


def fig_profeco():
    """Izquierda: efecto por grupo de productos (06). Derecha: precio en sedes − resto del
    país dentro de la misma cadena, producto y quincena (05b)."""
    gr = (pd.read_csv(C.TAB / "profeco_did_por_grupo.csv").dropna(subset=["ic95_inf"])
          .sort_values(["tipo", "beta"], ascending=[False, True]).reset_index(drop=True))
    eda = importlib.import_module("05b_profeco_eda")
    p, _ = eda.cargar()
    _, _, dif = eda.precios_uniformes(p)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8, 2.9), gridspec_kw={"width_ratios": [1.15, 1]})
    for i, r in gr.iterrows():
        color = GRIS if r.tipo == "Placebo" else NARANJA
        a1.plot([r.ic95_inf, r.ic95_sup], [i, i], color=color, lw=1.5, alpha=0.45, solid_capstyle="round")
        a1.scatter(r.beta, i, s=26, color=color, zorder=3, edgecolor="white", linewidth=0.6)
    a1.axvline(0, color=GRIS, lw=0.8)
    a1.set_yticks(np.arange(len(gr)))
    a1.set_yticklabels(gr.grupo.str.replace("Especial: ", "Especial Mundial: "), fontsize=8)
    corte = (gr.tipo == "Placebo").sum() - 0.5
    a1.axhline(corte, color="#c3c2b7", lw=0.6, ls=":")
    a1.text(1.0, corte - 0.4, "Placebo", transform=a1.get_yaxis_transform(), ha="right", va="top",
            fontsize=7.5, color=TEXTO2, style="italic")
    a1.text(1.0, len(gr) - 0.6, "Complementarios", transform=a1.get_yaxis_transform(), ha="right",
            va="top", fontsize=7.5, color=TEXTO2, style="italic")
    a1.set_xlabel("Efecto durante el Mundial (%)", fontsize=8.5, color=TEXTO2)
    a1.set_title("Efecto por grupo de productos (IC 95%)", loc="left", fontsize=9, color=TEXTO)

    a2.hist(dif.clip(-15, 15), bins=np.arange(-15.5, 16, 1), color=NARANJA, edgecolor="white", linewidth=0.5)
    a2.axvline(0, color=GRIS, lw=0.8)
    a2.set_xlabel("Precio en sedes − resto del país (%)", fontsize=8.5, color=TEXTO2)
    a2.set_ylabel("Número de casos", fontsize=8.5, color=TEXTO2)
    a2.set_title("Misma cadena y producto", loc="left", fontsize=9, color=TEXTO)
    a2.text(0.98, 0.95, f"mediana {dif.median():+.1f}%\nmedia {dif.mean():+.1f}%", transform=a2.transAxes,
            ha="right", va="top", fontsize=8, color=TEXTO)
    for ax in (a1, a2):
        estilo(ax)
    a1.grid(axis="y", visible=False)
    a1.grid(axis="x", color="#ecebe7", lw=0.8)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(C.FIG / "rep_profeco.png", dpi=250)
    plt.close(fig)


# --- Tablas en LaTeX ------------------------------------------------------------------
def num(x):
    """Número con 2 decimales; el signo menos va en modo matemático para que se vea bien."""
    s = f"{x:.2f}"
    return f"${s}$" if s.startswith("-") else s


def ic(inf, sup):
    return f"[{num(inf)}, {num(sup)}]"


def fila(*celdas):
    return " & ".join(celdas) + r" \\"


def p_txt(p):
    """p con 2 decimales, en negritas si es menor a 0.05 (significativo al 5%).

    Si con 2 decimales queda justo en un umbral (0.05 o 0.10), se usan 3 para que se vea de qué
    lado cae (p. ej., 0.097 es "Casi" y 0.048 es "Sí")."""
    s = f"{p:.2f}"
    if s in ("0.05", "0.10"):
        s = f"{p:.3f}"
    return rf"\textbf{{{s}}}" if p < 0.05 else s


def significativo(p, nota=""):
    """Sí (p < 0.05), Casi (0.05 ≤ p < 0.10) o No."""
    s = r"\textbf{Sí}" if p < 0.05 else "Casi" if p < 0.10 else "No"
    return f"{s} {nota}" if nota else s


def tabla1():
    """Efecto durante (β) y después (γ) del Mundial, INPC y PROFECO."""
    inpc = pd.read_csv(C.TAB / "tab_did_principal.csv")
    prof = pd.read_csv(C.TAB / "profeco_did_principal.csv")

    def inpc_fila(espec, etiqueta):
        d = inpc[inpc.especificacion == espec].set_index("coeficiente")
        b = d.loc[d.index.str.startswith("Durante")].iloc[0]
        g = d.loc[d.index.str.startswith("Después")].iloc[0]
        return fila(etiqueta, num(b.beta), ic(b.ic95_inf, b.ic95_sup), p_txt(b.p_permutacion),
                    num(g.beta), p_txt(g.p_permutacion))

    def prof_fila(conjunto, etiqueta):
        d = prof[prof.conjunto == conjunto]
        b = d[d.periodo.str.startswith("Durante")].iloc[0]
        g = d[d.periodo.str.startswith("Después")].iloc[0]
        return fila(etiqueta, num(b.beta), ic(b.ic95_inf, b.ic95_sup), p_txt(b.p_permutacion),
                    num(g.beta), p_txt(g.p_permutacion))

    lineas = [
        r"\begin{tabular}{@{}lrcrrr@{}}",
        r"\toprule",
        r"& \multicolumn{3}{c}{Durante el Mundial ($\beta$)} & \multicolumn{2}{c}{Después ($\gamma$)} \\",
        r"\cmidrule(lr){2-4}\cmidrule(l){5-6}",
        r"Grupo & $\beta$ & IC 95\% & $p$ & $\gamma$ & $p$ \\",
        r"\midrule",
        r"\multicolumn{6}{@{}l}{\emph{INPC: 3 sedes contra 52 ciudades}} \\",
        inpc_fila("Servicios", "Servicios (comida fuera de casa y transporte)"),
        inpc_fila("Bienes comerciables", "Bienes comerciables"),
        inpc_fila("Complementarios", "Todos los complementarios"),
        inpc_fila("Placebo", "Placebo"),
        r"\multicolumn{6}{@{}l}{\emph{PROFECO: mismo producto en la misma tienda, mayo contra el torneo}} \\",
        prof_fila("Bebidas, botanas y comida", "Cerveza, refrescos, agua, botanas, licores y pollo"),
        prof_fila("Placebo", "Placebo (detergentes, papel, aceite, arroz, leche)"),
        r"\bottomrule",
        r"\end{tabular}",
    ]
    return "\n".join(lineas) + "\n"


def heterogeneidad_inpc():
    """Servicios: sin avión, por producto y por sede, contra la base larga y la corta.

    Base larga = ene 2025–may 2026 (la principal); base corta = mar–may 2026. Usa las mismas
    funciones que 04_estimacion.py y 07_robustez.py. Por sede hay una sola ciudad tratada,
    así que el p compara a la sede con cada una de las 53 ciudades (inferir_una_sede).
    """
    est = importlib.import_module("04_estimacion")
    rob = importlib.import_module("07_robustez")
    y = rob.cargar()
    ciudades = sorted(y.index.get_level_values("ciudad").unique())
    perm = est.Permutaciones(ciudades)
    sin_avion = [g for g in est.GRUPOS["Servicios"] if g != rob.AEREO]
    filas = []
    for bloque, nombre, codigos, sede in (
            [("sin_avion", "Los 7 sin transporte aéreo", sin_avion, None)]
            + [("producto", NOMBRES_SERVICIOS[c], [c], None) for c in NOMBRES_SERVICIOS]
            + [("sede", corto, sin_avion, ciudad) for ciudad, corto in C.SEDES.items()]):
        fila_ = {"bloque": bloque, "grupo": nombre}
        for base, periodo in [("larga", rob.ANTES), ("corta", rob.BASE_CORTA)]:
            d = rob.delta(y, codigos, periodo, rob.T_MUNDIAL, ciudades)
            if sede is None:
                b, p_, inf, sup, _ = perm.inferir(d)
            else:
                b, p_, inf, sup = perm.inferir_una_sede(d, sede)
            fila_ |= {f"beta_{base}": float(b), f"p_{base}": float(p_),
                      f"inf_{base}": float(inf), f"sup_{base}": float(sup)}
        filas.append(fila_)
    tab = pd.DataFrame(filas)
    # Comprobación: la base larga reproduce las estimaciones de 04_estimacion.py.
    gen = pd.read_csv(C.TAB / "tab_did_por_generico.csv", dtype={"generico_cod": str})
    g = gen[gen.coeficiente == "beta_durante"].set_index("generico")
    for _, r in tab[tab.bloque == "producto"].iterrows():
        assert abs(g.loc[r.grupo, "beta"] - r.beta_larga) < 1e-4, r.grupo
    tab.round(6).to_csv(C.TAB / "rep_heterogeneidad_servicios.csv", index=False)
    return tab


NOMBRES_SERVICIOS = {"227": "Transporte aéreo", "219": "Estacionamiento", "222": "Autobús foráneo",
                     "246": "Servicios recreativos y centros nocturnos", "266": "Pizzas",
                     "265": "Loncherías, fondas y taquerías", "268": "Restaurantes", "225": "Taxi"}


def tabla2():
    """Heterogeneidad: servicios sin avión, por producto y por sede (dos bases), y cercanía."""
    het = heterogeneidad_inpc()
    dist = pd.read_csv(C.TAB / "profeco_heterogeneidad_distancia.csv")
    cerca = dist[(dist.conjunto == "Bebidas, botanas y comida") & (dist.cerca_de == "Estadio o Fan Fest")].iloc[0]
    n_cerca = int(cerca.filter(like="tiendas_cerca_").sum())

    def fila_het(r):
        return fila(r.grupo, num(r.beta_larga), ic(r.inf_larga, r.sup_larga), p_txt(r.p_larga),
                    num(r.beta_corta), p_txt(r.p_corta))

    def bloque(titulo):
        return r"\multicolumn{6}{@{}l}{\emph{" + titulo + r"}} \\"

    productos = het[het.bloque == "producto"].sort_values("beta_larga", ascending=False)
    sedes = het[het.bloque == "sede"].sort_values("beta_larga", ascending=False)
    lineas = [
        r"\begin{tabular}{@{}lrcrrr@{}}",
        r"\toprule",
        r"& \multicolumn{3}{c}{Contra ene 2025--may 2026 (principal)} & \multicolumn{2}{c}{Contra mar--may 2026} \\",
        r"\cmidrule(lr){2-4}\cmidrule(l){5-6}",
        r"Grupo & Efecto & IC 95\% & $p$ & Efecto & $p$ \\",
        r"\midrule",
        bloque("INPC, servicios: los 7 sin transporte aéreo, y cada uno de los 8 por separado"),
        fila_het(het[het.bloque == "sin_avion"].iloc[0]),
        *[fila_het(r) for _, r in productos.iterrows()],
        bloque("INPC, servicios sin transporte aéreo, cada sede contra las 52 ciudades"),
        *[fila_het(r) for _, r in sedes.iterrows()],
        bloque("PROFECO, bebidas y botanas: tiendas a 5 km o menos del estadio o Fan Fest, menos el resto"),
        fila(f"Cerca menos lejos, dentro de las sedes ({n_cerca} tiendas cerca)", num(cerca.efecto_cerca_menos_lejos),
             "--", p_txt(cerca.p_permutacion), "", ""),
        r"\bottomrule",
        r"\end{tabular}",
    ]
    return "\n".join(lineas) + "\n"


def tabla0():
    """Página 1: qué resultados son significativos al 5% y cuáles no.

    Lee los CSV de 04, 06, 07, 08 y la tabla de heterogeneidad que escribe tabla2(); por eso
    main() la escribe al final."""
    inpc = pd.read_csv(C.TAB / "tab_did_principal.csv")
    dur = inpc[inpc.coeficiente.str.startswith("Durante")].set_index("especificacion")
    rob = pd.read_csv(C.TAB / "tab_robustez.csv").set_index(["prueba", "grupo"])
    het = pd.read_csv(C.TAB / "rep_heterogeneidad_servicios.csv").set_index("grupo")
    prof = pd.read_csv(C.TAB / "profeco_did_principal.csv")
    beb = prof[(prof.conjunto == "Bebidas, botanas y comida") & prof.periodo.str.startswith("Durante")].iloc[0]
    licores = pd.read_csv(C.TAB / "nacional_profeco.csv").set_index("conjunto").loc["Vinos y licores"]
    triple = "Triple diferencia vs. 2020–2025 (base larga)"
    corta = "Base corta: mar–may 2026"

    def f(etiqueta, beta, inf, sup, p, nota=""):
        return fila(etiqueta, num(beta), ic(inf, sup) if pd.notna(inf) else "--", p_txt(p),
                    significativo(p, nota))

    def de(r):  # fila de tab_did_principal o tab_robustez
        return r.beta, r.ic95_inf, r.ic95_sup, r.p_permutacion

    def larga(sede):
        r = het.loc[sede]
        return r.beta_larga, r.inf_larga, r.sup_larga, r.p_larga

    def bloque(titulo):
        return r"\multicolumn{5}{@{}l}{\emph{" + titulo + r"}} \\"

    lineas = [
        r"\begin{tabular}{@{}lrcrl@{}}",
        r"\toprule",
        r"Resultado & Efecto (\%) & IC 95\% & $p$ & ¿Significativo? \\",
        r"\midrule",
        bloque("Servicios (INPC): comida fuera de casa y transporte"),
        f("Contra ene 2025--may 2026 (principal)", *de(dur.loc["Servicios"])),
        f("Descontando el verano de las sedes (triple diferencia)", *de(rob.loc[(triple, "Servicios")])),
        f("Solo el salto durante los partidos (contra mar--may 2026)", *de(rob.loc[(corta, "Servicios")])),
        f(r"\quad Lo mismo, sin avión", *de(rob.loc[(corta, "Servicios sin transporte aéreo")])),
        f("Guadalajara, sin avión (contra ene 2025--may 2026)", *larga("Guadalajara")),
        f("Monterrey, sin avión (contra ene 2025--may 2026)", *larga("Monterrey")),
        f("CDMX, sin avión (contra ene 2025--may 2026)", *larga("CDMX")),
        bloque("Bienes y placebos"),
        f("Bienes comerciables (INPC)", *de(dur.loc["Bienes comerciables"])),
        f("Cerveza, refrescos, agua, botanas, licores y pollo (PROFECO)", beb.beta, beb.ic95_inf, beb.ic95_sup, beb.p_permutacion),
        f("Placebo: productos ajenos al futbol (INPC)", *de(dur.loc["Placebo"]), nota="(se esperaba)"),
        f("Licores en todo el país (PROFECO, 2026 contra 2025)", licores.dif_vs_placebo, np.nan, np.nan,
          licores.p_permutacion, nota="(bajaron)"),
        r"\bottomrule",
        r"\end{tabular}",
    ]
    return "\n".join(lineas) + "\n"


def main():
    fig_estudio_evento()
    fig_profeco()
    for nombre, contenido in [("rep_tabla1_resultados.tex", tabla1()),
                              ("rep_tabla2_heterogeneidad.tex", tabla2()),
                              ("rep_tabla0_significancia.tex", tabla0())]:  # después de tabla2
        encabezado = "% Generado por code/09_figuras_reporte.py; no editar a mano.\n"
        (C.TAB / nombre).write_text(encabezado + contenido, encoding="utf-8")
        print(f"Escrito output/tables/{nombre}")


if __name__ == "__main__":
    main()
