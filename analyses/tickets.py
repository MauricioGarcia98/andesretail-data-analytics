"""Resuelve los 7 tickets de negocio contra el modelo dbt (DuckDB local o Databricks SQL).

Cada función: consulta SQL comentada → números → gráfico → conclusión guardada en output/.
Uso:  python analyses/tickets.py            (todos)   ·   python analyses/tickets.py T03
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
con = duckdb.connect(str(ROOT / "data" / "andes_analytics.duckdb"), read_only=True)
RESULTS: dict[str, dict] = {}

INK, MUTED, ACCENT, ACCENT2, GRID = "#1f2937", "#6b7280", "#2563eb", "#dc2626", "#e5e7eb"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.titleweight": "bold",
                     "axes.titlecolor": INK, "axes.titlesize": 12, "axes.titlelocation": "left"})


def q(sql: str):
    return con.sql(sql).df()


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def t01_conciliacion():
    """'El dashboard no cuadra con Finanzas.' Hipótesis: el dashboard muestra venta BRUTA."""
    d = q("""select sum(cierre_caja) finanzas, sum(venta_bruta_modelo) bruta, sum(venta_neta_modelo) neta,
                    max(abs(diferencia)) max_dif_dia
             from analytics.mart_conciliacion_finanzas""").iloc[0]
    RESULTS["T01"] = {"finanzas": d.finanzas, "bruta": d.bruta, "neta": d.neta,
                      "brecha_bruta_pct": (d.bruta / d.finanzas - 1) * 100, "max_dif_dia_neta": d.max_dif_dia}
    fig, ax = plt.subplots(figsize=(7, 3.2))
    vals = [d.finanzas / 1e9, d.bruta / 1e9, d.neta / 1e9]
    bars = ax.barh(["Cierre de caja (Finanzas)", "Dashboard viejo (venta bruta)", "Modelo nuevo (venta neta)"], vals,
                   color=[MUTED, ACCENT2, ACCENT])
    for b, v in zip(bars, vals, strict=True):
        ax.text(v, b.get_y() + b.get_height() / 2, f"  ${v:,.2f} mil M", va="center", color=INK)
    ax.set_title("T-01 · La diferencia eran las devoluciones")
    ax.set_xlabel("Venta 12 meses (miles de millones ARS)")
    ax.set_xlim(0, max(vals) * 1.25)
    save(fig, "T01_conciliacion.png")


def t02_caida_cordoba():
    """'¿Por qué cayeron las ventas de Salta la semana del 19/10?'"""
    d = q("""select v.fecha, t.store_id, sum(venta_neta) venta from analytics.fct_ventas v
             join analytics.dim_tienda t using (store_id)
             where t.provincia = 'Salta' and v.fecha between date '2026-10-05' and date '2026-11-01'
             group by 1, 2 order by 1""")
    piv = d.pivot(index="fecha", columns="store_id", values="venta").fillna(0)
    dias_con_venta = d.groupby("store_id").fecha.nunique()
    culpable = dias_con_venta.idxmin()   # la tienda con menos días con ventas en el período
    dias = q(f"""select fecha from analytics.dim_fecha f where fecha between date '2026-10-05' and date '2026-11-01'
                 and fecha not in (select distinct fecha from analytics.fct_ventas where store_id = '{culpable}') order by 1""")
    RESULTS["T02"] = {"tienda": culpable, "dias_sin_ventas": [str(x.date()) for x in dias.fecha],
                      "tiendas_salta": list(piv.columns)}
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for c in piv.columns:
        ax.plot(piv.index, piv[c] / 1e6, color=ACCENT2 if c == culpable else MUTED, lw=2.2 if c == culpable else 1,
                label=c if c == culpable else None)
    ax.set_title(f"T-02 · Salta: la caída es una sola tienda ({culpable}) sin ventas {len(dias)} días")
    ax.set_ylabel("Venta diaria (M ARS)")
    ax.legend(frameon=False)
    fig.autofmt_xdate()
    save(fig, "T02_caida_salta.png")


def t03_ab_test():
    """'¿Funcionó el cupón del 15% por email?' Experimento 04/05–14/06."""
    d = q("""with exp as (
               select c.customer_id, c.ab_group,
                      count(t.ticket_id) as compras, coalesce(sum(t.venta_neta), 0) as venta
               from analytics.dim_cliente c
               left join analytics.fct_tickets t on t.customer_id = c.customer_id
                    and t.fecha between date '2026-05-04' and date '2026-06-14'
               where c.ab_group is not null and c.fecha_alta < date '2026-05-04'
               group by 1, 2)
             select ab_group, count(*) n, avg(case when compras > 0 then 1.0 else 0 end) conv,
                    avg(compras) compras_x_cliente, avg(venta) venta_x_cliente, stddev(compras) sd
             from exp group by 1 order by 1""").set_index("ab_group")
    c, t = d.loc["control"], d.loc["tratamiento"]
    # Test z de diferencia de medias (compras por cliente): n grande → aproximación normal válida
    se = math.sqrt(c.sd ** 2 / c.n + t.sd ** 2 / t.n)
    z = (t.compras_x_cliente - c.compras_x_cliente) / se
    from scipy.stats import norm
    p = 2 * (1 - norm.cdf(abs(z)))
    uplift = (t.compras_x_cliente / c.compras_x_cliente - 1) * 100
    costo_desc = q("""select sum(qty*unit_price*discount_pct) from analytics.fct_ventas
                      where discount_pct = 0.15 and fecha between date '2026-05-04' and date '2026-06-14'""").iloc[0, 0]
    inc_venta = (t.venta_x_cliente - c.venta_x_cliente) * t.n
    RESULTS["T03"] = {"n_control": int(c.n), "n_trat": int(t.n), "compras_control": c.compras_x_cliente,
                      "compras_trat": t.compras_x_cliente, "uplift_pct": uplift, "z": z, "p_value": p,
                      "venta_incremental": inc_venta, "costo_descuento": costo_desc}
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.bar(["Control", "Tratamiento (cupón)"], [c.compras_x_cliente, t.compras_x_cliente], color=[MUTED, ACCENT],
           yerr=[1.96 * c.sd / math.sqrt(c.n), 1.96 * t.sd / math.sqrt(t.n)], capsize=6)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    ax.set_title(f"T-03 · Cupón: +{uplift:.1f}% compras por cliente (p={p:.3g})")
    ax.set_ylabel("Compras por cliente (6 semanas)")
    save(fig, "T03_ab_test.png")


def t04_cohortes():
    d = q("""select cohorte, mes_n, retencion from analytics.mart_cohortes
             where cohorte >= date '2025-12-01' and mes_n <= 6 order by 1, 2""")
    piv = d.pivot(index="cohorte", columns="mes_n", values="retencion")
    m1, m3 = piv[1].mean() * 100, piv[3].mean() * 100
    RESULTS["T04"] = {"retencion_mes1_prom": m1, "retencion_mes3_prom": m3}
    fig, ax = plt.subplots(figsize=(7, 4))
    im = ax.imshow(piv.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(piv.columns)), [f"M{c}" for c in piv.columns])
    ax.set_yticks(range(len(piv.index)), [x.strftime("%b %y") for x in piv.index])
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            if not math.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=8, color="white" if v > 0.6 else INK)
    ax.grid(False)
    ax.set_title("T-04 · Retención por cohorte de primera compra")
    fig.colorbar(im, ax=ax, fraction=0.03)
    save(fig, "T04_cohortes.png")


def t05_rfm():
    d = q("""select segmento_rfm, count(*) clientes, sum(monto) monto from analytics.mart_rfm group by 1 order by 3 desc""")
    d["pct_clientes"] = d.clientes / d.clientes.sum() * 100
    d["pct_monto"] = d.monto / d.monto.sum() * 100
    RESULTS["T05"] = d.round(1).to_dict(orient="records")
    fig, ax = plt.subplots(figsize=(7, 3.4))
    y = range(len(d))
    ax.barh([i + 0.2 for i in y], d.pct_monto, height=0.4, color=ACCENT, label="% de la venta")
    ax.barh([i - 0.2 for i in y], d.pct_clientes, height=0.4, color=MUTED, label="% de clientes")
    ax.set_yticks(list(y), d.segmento_rfm)
    ax.invert_yaxis()
    ax.legend(frameon=False)
    ax.set_title("T-05 · Segmentos RFM: quién genera la venta")
    save(fig, "T05_rfm.png")


def t06_canasta():
    """Market basket: pares de categorías/productos con mayor lift. lift = P(A∩B) / (P(A)·P(B))."""
    d = q("""with tp as (select distinct v.ticket_id, split_part(p.descripcion, ' ', 1) as prod
                         from analytics.fct_ventas v join analytics.dim_producto p using (sku) where event_type = 'sale'),
                  n as (select count(distinct ticket_id) n from tp),
                  s as (select prod, count(*) c from tp group by 1),
                  pares as (select a.prod a, b.prod b, count(*) ab from tp a join tp b
                            on a.ticket_id = b.ticket_id and a.prod < b.prod group by 1, 2)
             select a, b, ab, round(ab * n.n * 1.0 / (sa.c * sb.c), 2) lift
             from pares, n join s sa on sa.prod = a join s sb on sb.prod = b
             where ab > 500 order by lift desc limit 8""")
    RESULTS["T06"] = d.to_dict(orient="records")
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.barh([f"{r.a} + {r.b}" for r in d.itertuples()], d.lift, color=ACCENT)
    ax.axvline(1, color=ACCENT2, ls="--", lw=1)
    ax.invert_yaxis()
    ax.set_title("T-06 · Productos que se compran juntos (lift > 1 = afinidad)")
    ax.set_xlabel("Lift")
    save(fig, "T06_canasta.png")


def t07_elasticidad():
    """Aumento de Bebidas +18% el 1/9. Comparación 8 semanas antes vs después, contra el resto (diferencia en diferencias)."""
    d = q("""select case when p.categoria = 'Bebidas' then 'Bebidas' else 'Resto' end grupo,
                    case when fecha >= date '2026-09-01' then 'post' else 'pre' end periodo,
                    sum(qty) unidades, avg(unit_price) precio
             from analytics.fct_ventas v join analytics.dim_producto p using (sku)
             where event_type = 'sale' and fecha between date '2026-07-07' and date '2026-10-26'
             group by 1, 2""").set_index(["grupo", "periodo"])
    du = lambda g: d.loc[(g, "post"), "unidades"] / d.loc[(g, "pre"), "unidades"] - 1
    dp = lambda g: d.loc[(g, "post"), "precio"] / d.loc[(g, "pre"), "precio"] - 1
    did_q = du("Bebidas") - du("Resto")
    did_p = dp("Bebidas") - dp("Resto")
    RESULTS["T07"] = {"var_unid_bebidas": du("Bebidas") * 100, "var_unid_resto": du("Resto") * 100,
                      "var_precio_relativa": did_p * 100, "elasticidad": did_q / did_p}
    w = q("""select {{w}} semana, sum(case when p.categoria='Bebidas' then qty end) bebidas, sum(case when p.categoria<>'Bebidas' then qty end) resto
             from analytics.fct_ventas v join analytics.dim_producto p using (sku)
             where event_type='sale' and fecha between date '2026-07-06' and date '2026-10-25' group by 1 order by 1""".replace("{{w}}", "date_trunc('week', fecha)"))
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(w.semana, w.bebidas / w.bebidas.iloc[:8].mean() * 100, color=ACCENT2, lw=2, label="Bebidas")
    ax.plot(w.semana, w.resto / w.resto.iloc[:8].mean() * 100, color=MUTED, lw=1.5, label="Resto")
    hike = w.semana[w.semana >= "2026-08-31"].iloc[0]   # semana que contiene el 1/9
    ax.axvline(hike, color=INK, ls="--", lw=1)
    ax.text(hike, 112, " aumento +18% (1/9)", color=INK)
    ax.set_ylabel("Unidades (índice, pre = 100)")
    ax.legend(frameon=False)
    ax.set_title(f"T-07 · Elasticidad precio de Bebidas ≈ {did_q / did_p:.2f}")
    save(fig, "T07_elasticidad.png")


ALL = {"T01": t01_conciliacion, "T02": t02_caida_cordoba, "T03": t03_ab_test, "T04": t04_cohortes,
       "T05": t05_rfm, "T06": t06_canasta, "T07": t07_elasticidad}

if __name__ == "__main__":
    for k in (sys.argv[1:] or ALL):
        ALL[k]()
        print(k, json.dumps(RESULTS[k], default=float, ensure_ascii=False)[:400])
    (OUT / "resultados.json").write_text(json.dumps(RESULTS, default=float, ensure_ascii=False, indent=2), encoding="utf-8")
