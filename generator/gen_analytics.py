"""Generador de 12 meses de historia comercial de AndesRetail para análisis.

A diferencia del proyecto de ingeniería (que simula eventos en vivo), acá importa la HISTORIA:
para medir retención, estacionalidad o un experimento necesitás meses de datos coherentes.

Eventos de negocio "plantados" a propósito (cada uno es un ticket a resolver):
  T-02  Tienda T017 (Córdoba) sin sistema de cobro 3 días → caída de ventas regional
  T-03  Experimento A/B: cupón 15% por email a la mitad de los socios (6 semanas)
  T-07  Aumento de precio de Bebidas +18% el 1/sep → cae el volumen (elasticidad)
  T-06  Combos naturales: fernet + gaseosa cola, asado + carbón... (se compran juntos)
  T-01  Devoluciones ~2%: si no se restan, el dashboard "no cuadra" con Finanzas

Uso:  python generator/gen_analytics.py --out data --customers 8000
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from catalog import build_products, build_stores

rng = np.random.default_rng(2026)
START, END = date(2025, 12, 1), date(2026, 11, 30)
AB_START, AB_END = date(2026, 5, 4), date(2026, 6, 14)
PRICE_HIKE = date(2026, 9, 1)
OUTAGE = (date(2026, 10, 20), date(2026, 10, 22), "T017")
SEASON = {12: 1.35, 1: 1.0, 2: 0.9, 3: 0.95, 4: 0.95, 5: 1.0, 6: 1.05, 7: 1.1, 8: 0.95, 9: 1.0, 10: 1.0, 11: 1.05}
PAIRS = [("Fernet", "Gaseosa cola"), ("Asado", "Papa"), ("Yerba", "Azúcar"), ("Fideos", "Tomate triturado"),
         ("Leche", "Dulce de leche")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--customers", type=int, default=8000)
    ap.add_argument("--tickets-per-day", type=int, default=900)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    stores = pd.DataFrame([s.__dict__ for s in build_stores()])
    products = pd.DataFrame([p.__dict__ for p in build_products()])
    n = a.customers
    signup = pd.to_datetime(START) - pd.to_timedelta(rng.integers(0, 900, n), "D")
    signup = signup.where(rng.random(n) > 0.35, pd.to_datetime(START) + pd.to_timedelta(rng.integers(0, 360, n), "D"))
    customers = pd.DataFrame({
        "customer_id": [f"C{i:06d}" for i in range(1, n + 1)],
        "fecha_alta": signup.date,
        "provincia": rng.choice(stores.provincia.unique(), n),
        "segmento_club": rng.choice(["club_oro", "club", "ocasional"], n, p=[0.1, 0.4, 0.5]),
        "home_store": rng.choice(stores.store_id, n, p=(stores.peso_ventas / stores.peso_ventas.sum()).values),
        "propension": rng.gamma(1.5, 1.0, n),  # cuán seguido compra (heterogeneidad real)
    })
    # Experimento A/B: asignación ALEATORIA entre socios con email (la aleatorización es lo que permite
    # atribuir causalidad; si Marketing eligiera "los mejores clientes", el resultado estaría sesgado).
    customers["ab_group"] = np.where(rng.random(n) < 0.5, "tratamiento", "control")
    customers.loc[customers.segmento_club == "ocasional", "ab_group"] = None

    prod_by_name = {base: products[products.descripcion.str.startswith(base)] for pair in PAIRS for base in pair}
    lines, ticket_seq = [], 0
    day = START
    store_w = (stores.peso_ventas / stores.peso_ventas.sum()).values
    cust_w = (customers.propension / customers.propension.sum()).values
    while day <= END:
        factor = SEASON[day.month] * (1.3 if day.weekday() >= 5 else 1.0)
        k = int(a.tickets_per_day * factor * rng.uniform(0.92, 1.08))
        st_idx = rng.choice(len(stores), k, p=store_w)
        identified = rng.random(k) > 0.4
        cust_idx = rng.choice(n, k, p=cust_w)
        for t in range(k):
            store = stores.store_id.iat[st_idx[t]]
            if OUTAGE[0] <= day <= OUTAGE[1] and store == OUTAGE[2]:
                continue  # T-02: la tienda no pudo cobrar
            cust = customers.iloc[cust_idx[t]] if identified[t] else None
            if cust is not None and pd.Timestamp(cust.fecha_alta) > pd.Timestamp(day):
                cust = None
            in_ab = cust is not None and cust.ab_group == "tratamiento" and AB_START <= day <= AB_END
            ticket_seq += 1
            tid = f"{store}-{day:%Y%m%d}-{ticket_seq}"
            is_return = rng.random() < 0.02
            items = products.sample(int(rng.integers(1, 7)), random_state=int(rng.integers(1e9)))
            if rng.random() < 0.18:  # T-06: combos
                a1, b1 = PAIRS[int(rng.integers(len(PAIRS)))]
                items = pd.concat([items, prod_by_name[a1].sample(1, random_state=int(rng.integers(1e9))),
                                   prod_by_name[b1].sample(1, random_state=int(rng.integers(1e9)))])
            for ln, p in enumerate(items.itertuples(), 1):
                price = p.precio_lista * (1 + 0.025 * ((day - START).days / 30))  # inflación ~2,5% mensual
                qty = int(rng.choice([1, 1, 1, 2, 2, 3]))
                if p.categoria == "Bebidas" and day >= PRICE_HIKE:
                    price *= 1.18
                    if rng.random() < 0.22:   # T-07: parte de la demanda se pierde con el aumento
                        continue
                disc = 0.15 if in_ab else (0.2 if rng.random() < 0.08 else 0.0)
                lines.append((tid, ln, day, store, None if cust is None else cust.customer_id, p.sku,
                              -qty if is_return else qty, round(price, 2), disc, "return" if is_return else "sale"))
        # T-03: el tratamiento compra un poco más seguido durante el experimento (efecto real ~ +6%)
        if AB_START <= day <= AB_END:
            extra = customers[(customers.ab_group == "tratamiento")].sample(int(k * 0.025), random_state=int(rng.integers(1e9)))
            for c in extra.itertuples():
                ticket_seq += 1
                for ln, p in enumerate(products.sample(3, random_state=int(rng.integers(1e9))).itertuples(), 1):
                    lines.append((f"{c.home_store}-{day:%Y%m%d}-{ticket_seq}", ln, day, c.home_store, c.customer_id,
                                  p.sku, 1, round(p.precio_lista * (1 + 0.025 * ((day - START).days / 30)), 2), 0.15, "sale"))
        day += timedelta(days=1)

    sales = pd.DataFrame(lines, columns=["ticket_id", "line_no", "sale_date", "store_id", "customer_id", "sku", "qty",
                                         "unit_price", "discount_pct", "event_type"])
    sales["sale_date"] = pd.to_datetime(sales.sale_date)
    # Cierre de caja que reporta Finanzas (T-01): venta NETA de devoluciones, por tienda y día
    fin = (sales.assign(neto=sales.qty * sales.unit_price * (1 - sales.discount_pct))
           .groupby(["sale_date", "store_id"], as_index=False).neto.sum().rename(columns={"neto": "cierre_caja"}))
    fin["cierre_caja"] = fin.cierre_caja.round(2)

    for name, df in {"sales_lines": sales, "stores": stores, "products": products,
                     "customers": customers.drop(columns=["propension"]), "finance_cash_close": fin}.items():
        df.to_parquet(out / f"{name}.parquet", index=False)
        print(f"{name:<20} {len(df):>9,} filas")


if __name__ == "__main__":
    main()
