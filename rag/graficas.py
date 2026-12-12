"""Generador de gráficas limpias en PNG (en memoria) para respuestas visuales en Telegram.

Solo se invoca cuando la consulta compara 2 o más elementos (precios, presupuestos,
becas, cupos o evolución por periodo). Usa la API orientada a objetos de Matplotlib
(`Figure` + backend `Agg`) para ser 100% segura en hilos concurrentes.
"""
import io

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

AZUL_UNI = "#12346E"
VERDE_CUPOS = "#2A9D8F"
NARANJA_ACENTO = "#E76F51"
GRIS_GRID = "#D9E2EC"
FONDO = "#FAFBFD"


def _cop_corto(valor: float) -> str:
    if valor >= 1_000_000:
        return f"${valor / 1_000_000:.2f}M"
    return "$" + f"{valor:,.0f}".replace(",", ".")


def _cop_exacto(valor: float) -> str:
    return "$" + f"{valor:,.0f}".replace(",", ".")


def _render_png(fig: Figure) -> bytes:
    buf = io.BytesIO()
    FigureCanvasAgg(fig)
    fig.tight_layout(pad=1.3)
    fig.savefig(buf, format="png", dpi=150, facecolor=fig.get_facecolor())
    return buf.getvalue()


def _estilizar_ejes(ax) -> None:
    ax.set_facecolor(FONDO)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#829AB1")
    ax.spines["bottom"].set_color("#829AB1")
    ax.tick_params(colors="#243B53", labelsize=9)


def generar_grafica_precios(
    filas: list[dict],
    titulo: str = "Comparativa de Matrícula Semestral (2027-1)",
    presupuesto_max: float | None = None,
) -> bytes | None:
    """Gráfica de barras horizontales comparando valor neto del semestre (COP)."""
    if len(filas) < 2:
        return None

    muestra = filas[:10]
    etiquetas = []
    valores = []
    for r in muestra:
        prog = r["nombre_programa"]
        if len(prog) > 30:
            prog = prog[:28] + "…"
        etiquetas.append(f"{prog}\n({r['ciudad']} · {r['modalidad']})")
        valores.append(float(r["valor_semestre_neto_cop"]))

    alto = max(3.4, 0.62 * len(muestra) + 1.4)
    fig = Figure(figsize=(8.4, alto), facecolor=FONDO)
    ax = fig.add_subplot(111)
    _estilizar_ejes(ax)

    colores = [VERDE_CUPOS if i == 0 else AZUL_UNI for i in range(len(valores))]
    barras = ax.barh(etiquetas, valores, color=colores, height=0.62)
    ax.invert_yaxis()
    ax.grid(axis="x", linestyle="--", alpha=0.55, color=GRIS_GRID)
    ax.set_axisbelow(True)

    max_val = max(valores + ([presupuesto_max] if presupuesto_max else [0]))
    ax.set_xlim(0, max_val * 1.24)
    ax.xaxis.set_major_formatter(lambda x, _pos: _cop_corto(x))
    ax.set_title(titulo, fontsize=11.5, fontweight="bold", color="#102A43", pad=12)

    for barra, val in zip(barras, valores):
        ax.text(
            val + max_val * 0.015,
            barra.get_y() + barra.get_height() / 2,
            _cop_exacto(val),
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
            color="#102A43",
        )

    if presupuesto_max is not None:
        ax.axvline(presupuesto_max, color=NARANJA_ACENTO, linestyle="--", linewidth=1.8)
        ax.text(
            presupuesto_max,
            -0.55,
            f"Presupuesto máx.: {_cop_exacto(presupuesto_max)}",
            color=NARANJA_ACENTO,
            fontsize=8.5,
            fontweight="bold",
            ha="right",
        )

    return _render_png(fig)


def generar_grafica_becas(filas_becas: list[dict]) -> bytes | None:
    """Gráfica de barras horizontales con el porcentaje de descuento de cada beca."""
    if len(filas_becas) < 2:
        return None

    etiquetas = [r["nombre_beca"] for r in filas_becas]
    descuentos = [float(r["porcentaje_descuento"]) for r in filas_becas]

    fig = Figure(figsize=(8.0, max(3.2, 0.72 * len(etiquetas) + 1.3)), facecolor=FONDO)
    ax = fig.add_subplot(111)
    _estilizar_ejes(ax)

    barras = ax.barh(etiquetas, descuentos, color=VERDE_CUPOS, height=0.58)
    ax.invert_yaxis()
    ax.grid(axis="x", linestyle="--", alpha=0.55, color=GRIS_GRID)
    ax.set_axisbelow(True)
    ax.set_xlim(0, max(descuentos) * 1.28)
    ax.set_xlabel("Descuento sobre matrícula (%)", fontsize=9.5, color="#334E68")
    ax.set_title("Becas y Beneficios Disponibles (2027-1)", fontsize=11.5, fontweight="bold", color="#102A43", pad=12)

    for barra, pct, fila in zip(barras, descuentos, filas_becas):
        prom = float(fila["promedio_minimo_requerido"])
        ax.text(
            pct + 1.2,
            barra.get_y() + barra.get_height() / 2,
            f"{pct:.0f}%  (prom. mín. {prom:.1f})",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
            color="#102A43",
        )

    return _render_png(fig)


def generar_grafica_resumen(
    filas: list[dict],
    etiqueta_dim: str,
    periodo_txt: str,
) -> bytes | None:
    """Gráfica visual de Matriculados vs. Cupos Disponibles (o evolución por periodo)."""
    if len(filas) < 2:
        return None

    etiquetas = [
        r["dimension"] if len(str(r["dimension"])) <= 28 else str(r["dimension"])[:26] + "…"
        for r in filas
    ]
    matriculados = [int(r["total_matriculados"]) for r in filas]
    disponibles = [int(r["cupos_disponibles"]) for r in filas]

    fig = Figure(figsize=(8.4, max(3.8, 0.65 * len(etiquetas) + 1.6)), facecolor=FONDO)
    ax = fig.add_subplot(111)
    _estilizar_ejes(ax)

    if etiqueta_dim.lower() == "periodo":
        inscritos = [int(r["total_inscritos"]) for r in filas]
        ax.plot(etiquetas, inscritos, marker="o", linewidth=2.2, color=NARANJA_ACENTO, label="Inscritos")
        ax.plot(etiquetas, matriculados, marker="s", linewidth=2.4, color=AZUL_UNI, label="Matriculados")
        for x, y in zip(etiquetas, matriculados):
            ax.annotate(str(y), (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5, fontweight="bold", color=AZUL_UNI)
        ax.grid(axis="y", linestyle="--", alpha=0.55, color=GRIS_GRID)
        ax.set_ylabel("Estudiantes", fontsize=9.5, color="#334E68")
        ax.set_title(f"Evolución de Inscritos y Matriculados ({periodo_txt})", fontsize=11.5, fontweight="bold", color="#102A43", pad=12)
        ax.legend(frameon=False, fontsize=9)
    else:
        y_pos = list(range(len(etiquetas)))
        ax.barh(y_pos, matriculados, color=AZUL_UNI, height=0.58, label="Matriculados")
        if any(d > 0 for d in disponibles):
            ax.barh(y_pos, disponibles, left=matriculados, color=VERDE_CUPOS, height=0.58, label="Cupos disponibles")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(etiquetas)
        ax.invert_yaxis()
        ax.grid(axis="x", linestyle="--", alpha=0.55, color=GRIS_GRID)
        ax.set_axisbelow(True)

        totales = [m + d for m, d in zip(matriculados, disponibles)]
        max_tot = max(totales) if totales else 1
        ax.set_xlim(0, max_tot * 1.28)
        for i, (m, d) in enumerate(zip(matriculados, disponibles)):
            txt = f"{m} mat. / {d} disp." if d > 0 else f"{m} mat."
            ax.text(m + d + max_tot * 0.015, i, txt, va="center", ha="left", fontsize=8.5, fontweight="bold", color="#102A43")

        ax.set_xlabel("Número de estudiantes / cupos", fontsize=9.5, color="#334E68")
        ax.set_title(f"Matriculados y Cupos por {etiqueta_dim} ({periodo_txt})", fontsize=11.5, fontweight="bold", color="#102A43", pad=12)
        ax.legend(frameon=False, loc="lower right", fontsize=9)

    return _render_png(fig)
