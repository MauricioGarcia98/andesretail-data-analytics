-- Dimensión fecha: permite filtrar por semana, mes, fin de semana, feriado, etc. sin calcularlo en cada consulta.
with d as ({{ date_spine('2025-12-01', '2026-11-30') }})
select fecha,
       extract(year from fecha)  as anio,
       extract(month from fecha) as mes,
       {{ dbt.date_trunc('week', 'fecha') }}  as semana,
       {{ dbt.date_trunc('month', 'fecha') }} as mes_inicio,
       {{ is_weekend('fecha') }} as es_fin_de_semana
from d
