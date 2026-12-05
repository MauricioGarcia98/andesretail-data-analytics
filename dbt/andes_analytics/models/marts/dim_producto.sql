select *, round(1 - costo / precio_lista, 4) as margen_lista from {{ ref('stg_products') }}
