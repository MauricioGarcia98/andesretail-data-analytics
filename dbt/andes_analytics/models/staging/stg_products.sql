select sku, descripcion, categoria, marca, proveedor_id, precio_lista, costo from {{ raw('products') }}
