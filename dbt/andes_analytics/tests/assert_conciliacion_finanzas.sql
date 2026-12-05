-- Si la venta neta del modelo difiere del cierre de caja en más de 0,5% en algún día/tienda, falla.
select * from {{ ref('mart_conciliacion_finanzas') }}
where abs(diferencia) > 0.005 * abs(cierre_caja) and cierre_caja <> 0
