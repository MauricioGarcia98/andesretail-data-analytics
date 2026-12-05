select cast(sale_date as date) fecha, store_id, cierre_caja from {{ raw('finance_cash_close') }}
