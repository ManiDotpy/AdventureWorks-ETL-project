-- =============================================================================
-- Consultas de Validación y Análisis - AdventureWorks_Datamarts
-- Cubre conteo de filas, integridad referencial y las preguntas del instructor:
--   1. Ventas a través del tiempo (año, semestre, trimestre, mes)
--   2. Ventas a través de sucursales (país, ciudad, sucursal específica)
--   3. Detalle de venta cruzado con dimensiones (fechas, sucursal, producto)
-- =============================================================================

USE AdventureWorks_Datamarts;
GO

-- 1. Conteo de filas cargadas en las 11 dimensiones y 2 tablas de hechos
SELECT 'DimDate'               AS Tabla, COUNT(*) AS Filas FROM dbo.DimDate
UNION ALL SELECT 'DimCurrency',           COUNT(*) FROM dbo.DimCurrency
UNION ALL SELECT 'DimPromotion',          COUNT(*) FROM dbo.DimPromotion
UNION ALL SELECT 'DimSalesTerritory',     COUNT(*) FROM dbo.DimSalesTerritory
UNION ALL SELECT 'DimProductCategory',    COUNT(*) FROM dbo.DimProductCategory
UNION ALL SELECT 'DimProductSubcategory', COUNT(*) FROM dbo.DimProductSubcategory
UNION ALL SELECT 'DimProduct',            COUNT(*) FROM dbo.DimProduct
UNION ALL SELECT 'DimGeography',          COUNT(*) FROM dbo.DimGeography
UNION ALL SELECT 'DimCustomer',           COUNT(*) FROM dbo.DimCustomer
UNION ALL SELECT 'DimReseller',           COUNT(*) FROM dbo.DimReseller
UNION ALL SELECT 'DimEmployee',           COUNT(*) FROM dbo.DimEmployee
UNION ALL SELECT 'FactInternetSales',     COUNT(*) FROM dbo.FactInternetSales
UNION ALL SELECT 'FactResellerSales',     COUNT(*) FROM dbo.FactResellerSales;
GO

-- 1B. Reconciliación matemática contra el OLTP (AdventureWorks2025):
--     Verifica 0 pérdida de filas, 0 duplicados y $0.00 de diferencia en montos
WITH OLTP_Resumen AS (
    SELECT
        CASE WHEN h.OnlineOrderFlag = 1 THEN 'Internet Sales' ELSE 'Reseller Sales' END AS Canal,
        COUNT(*)                                  AS Lineas_OLTP,
        COUNT(DISTINCT h.SalesOrderNumber)        AS Pedidos_OLTP,
        SUM(CAST(d.OrderQty AS INT))              AS Unidades_OLTP,
        ROUND(SUM(CAST(d.LineTotal AS MONEY)), 2) AS Ventas_OLTP
    FROM AdventureWorks2025.Sales.SalesOrderHeader h
    INNER JOIN AdventureWorks2025.Sales.SalesOrderDetail d ON h.SalesOrderID = d.SalesOrderID
    GROUP BY h.OnlineOrderFlag
),
OLTP_Header AS (
    SELECT
        CASE WHEN OnlineOrderFlag = 1 THEN 'Internet Sales' ELSE 'Reseller Sales' END AS Canal,
        ROUND(SUM(CAST(TaxAmt AS FLOAT)), 2)  AS Impuestos_OLTP,
        ROUND(SUM(CAST(Freight AS FLOAT)), 2) AS Flete_OLTP
    FROM AdventureWorks2025.Sales.SalesOrderHeader
    GROUP BY OnlineOrderFlag
),
DW_Resumen AS (
    SELECT
        'Internet Sales'                                               AS Canal,
        COUNT(*)                                                       AS Lineas_ETL,
        COUNT(*) - COUNT(DISTINCT CONCAT(SalesOrderNumber, '-', SalesOrderLineNumber)) AS Duplicados_ETL,
        COUNT(DISTINCT SalesOrderNumber)                               AS Pedidos_ETL,
        SUM(CAST(OrderQuantity AS INT))                                AS Unidades_ETL,
        ROUND(SUM(CAST(SalesAmount AS MONEY)), 2)                      AS Ventas_ETL,
        ROUND(SUM(CAST(TaxAmt AS FLOAT)), 2)                           AS Impuestos_ETL,
        ROUND(SUM(CAST(Freight AS FLOAT)), 2)                          AS Flete_ETL
    FROM dbo.FactInternetSales
    UNION ALL
    SELECT
        'Reseller Sales',
        COUNT(*),
        COUNT(*) - COUNT(DISTINCT CONCAT(SalesOrderNumber, '-', SalesOrderLineNumber)),
        COUNT(DISTINCT SalesOrderNumber),
        SUM(CAST(OrderQuantity AS INT)),
        ROUND(SUM(CAST(SalesAmount AS FLOAT)), 2),
        ROUND(SUM(CAST(TaxAmt AS FLOAT)), 2),
        ROUND(SUM(CAST(Freight AS FLOAT)), 2)
    FROM dbo.FactResellerSales
)
SELECT
    o.Canal,
    o.Lineas_OLTP,
    dw.Lineas_ETL,
    dw.Lineas_ETL - o.Lineas_OLTP                AS Dif_Lineas,
    dw.Duplicados_ETL,
    o.Pedidos_OLTP,
    dw.Pedidos_ETL,
    o.Unidades_OLTP,
    dw.Unidades_ETL,
    o.Ventas_OLTP,
    dw.Ventas_ETL,
    ROUND(dw.Ventas_ETL - o.Ventas_OLTP, 2)      AS Dif_Ventas,
    ROUND(dw.Impuestos_ETL - oh.Impuestos_OLTP, 2) AS Dif_Impuestos,
    ROUND(dw.Flete_ETL - oh.Flete_OLTP, 2)       AS Dif_Flete
FROM OLTP_Resumen o
INNER JOIN OLTP_Header oh ON o.Canal = oh.Canal
INNER JOIN DW_Resumen dw  ON o.Canal = dw.Canal
ORDER BY o.Canal;
GO

-- 2. Ventas a través del tiempo (Año, Semestre, Trimestre, Mes) - Ambos Datamarts
SELECT
    'Internet Sales'      AS Canal,
    d.CalendarYear        AS [Año],
    d.CalendarSemester    AS Semestre,
    d.CalendarQuarter     AS Trimestre,
    d.MonthNumberOfYear   AS MesNum,
    d.SpanishMonthName    AS Mes,
    SUM(f.OrderQuantity)  AS TotalUnidades,
    SUM(f.SalesAmount)    AS TotalVentas
FROM dbo.FactInternetSales f
INNER JOIN dbo.DimDate d ON f.OrderDateKey = d.DateKey
GROUP BY d.CalendarYear, d.CalendarSemester, d.CalendarQuarter, d.MonthNumberOfYear, d.SpanishMonthName
UNION ALL
SELECT
    'Reseller Sales'      AS Canal,
    d.CalendarYear        AS [Año],
    d.CalendarSemester    AS Semestre,
    d.CalendarQuarter     AS Trimestre,
    d.MonthNumberOfYear   AS MesNum,
    d.SpanishMonthName    AS Mes,
    SUM(f.OrderQuantity)  AS TotalUnidades,
    SUM(f.SalesAmount)    AS TotalVentas
FROM dbo.FactResellerSales f
INNER JOIN dbo.DimDate d ON f.OrderDateKey = d.DateKey
GROUP BY d.CalendarYear, d.CalendarSemester, d.CalendarQuarter, d.MonthNumberOfYear, d.SpanishMonthName
ORDER BY Canal, [Año], Semestre, Trimestre, MesNum;
GO

-- 3. Ventas a través de las sucursales (País, Ciudad y Sucursal específica)
SELECT
    g.EnglishCountryRegionName AS [País],
    g.City                     AS Ciudad,
    r.ResellerName             AS Sucursal,
    COUNT(DISTINCT f.SalesOrderNumber) AS TotalPedidos,
    SUM(f.OrderQuantity)       AS TotalUnidades,
    SUM(f.SalesAmount)         AS TotalVentas
FROM dbo.FactResellerSales f
INNER JOIN dbo.DimReseller r   ON f.ResellerKey = r.ResellerKey
LEFT JOIN  dbo.DimGeography g  ON r.GeographyKey = g.GeographyKey
GROUP BY g.EnglishCountryRegionName, g.City, r.ResellerName
ORDER BY TotalVentas DESC;
GO

-- 4. Detalle de venta (Reseller Sales) mostrando info de Fecha, Sucursal y Producto
SELECT TOP 50
    f.SalesOrderNumber,
    f.SalesOrderLineNumber,
    -- Dimensión Fechas
    d.FullDateAlternateKey         AS FechaPedido,
    d.CalendarYear                 AS [Año],
    d.CalendarSemester             AS Semestre,
    d.CalendarQuarter              AS Trimestre,
    d.SpanishMonthName             AS Mes,
    -- Dimensión Sucursal + Geografía
    r.ResellerName                 AS Sucursal,
    g.City                         AS Ciudad,
    g.EnglishCountryRegionName     AS [País],
    -- Dimensión Producto (Copo de Nieve)
    p.EnglishProductName           AS Producto,
    ps.EnglishProductSubcategoryName AS [Subcategoría],
    pc.EnglishProductCategoryName  AS [Categoría],
    -- Medidas
    f.OrderQuantity,
    f.UnitPrice,
    f.DiscountAmount,
    f.SalesAmount,
    f.TotalProductCost,
    f.TaxAmt,
    f.Freight
FROM dbo.FactResellerSales f
INNER JOIN dbo.DimDate d                  ON f.OrderDateKey = d.DateKey
INNER JOIN dbo.DimReseller r              ON f.ResellerKey = r.ResellerKey
LEFT JOIN  dbo.DimGeography g             ON r.GeographyKey = g.GeographyKey
INNER JOIN dbo.DimProduct p               ON f.ProductKey = p.ProductKey
LEFT JOIN  dbo.DimProductSubcategory ps   ON p.ProductSubcategoryKey = ps.ProductSubcategoryKey
LEFT JOIN  dbo.DimProductCategory pc      ON ps.ProductCategoryKey = pc.ProductCategoryKey
ORDER BY d.FullDateAlternateKey DESC, f.SalesOrderNumber, f.SalesOrderLineNumber;
GO

-- 5. Detalle de venta (Internet Sales) mostrando info de Fecha, Cliente/Geografía y Producto
SELECT TOP 50
    f.SalesOrderNumber,
    f.SalesOrderLineNumber,
    -- Dimensión Fechas
    d.FullDateAlternateKey         AS FechaPedido,
    d.CalendarYear                 AS [Año],
    d.CalendarSemester             AS Semestre,
    d.CalendarQuarter              AS Trimestre,
    d.SpanishMonthName             AS Mes,
    -- Dimensión Cliente + Geografía + Territorio
    CONCAT(c.FirstName, ' ', c.LastName) AS Cliente,
    g.City                         AS Ciudad,
    g.EnglishCountryRegionName     AS [País],
    t.SalesTerritoryRegion         AS Territorio,
    -- Dimensión Producto (Copo de Nieve)
    p.EnglishProductName           AS Producto,
    ps.EnglishProductSubcategoryName AS [Subcategoría],
    pc.EnglishProductCategoryName  AS [Categoría],
    -- Medidas
    f.OrderQuantity,
    f.UnitPrice,
    f.DiscountAmount,
    f.SalesAmount,
    f.TotalProductCost,
    f.TaxAmt,
    f.Freight
FROM dbo.FactInternetSales f
INNER JOIN dbo.DimDate d                  ON f.OrderDateKey = d.DateKey
INNER JOIN dbo.DimCustomer c              ON f.CustomerKey = c.CustomerKey
LEFT JOIN  dbo.DimGeography g             ON c.GeographyKey = g.GeographyKey
INNER JOIN dbo.DimSalesTerritory t        ON f.SalesTerritoryKey = t.SalesTerritoryKey
INNER JOIN dbo.DimProduct p               ON f.ProductKey = p.ProductKey
LEFT JOIN  dbo.DimProductSubcategory ps   ON p.ProductSubcategoryKey = ps.ProductSubcategoryKey
LEFT JOIN  dbo.DimProductCategory pc      ON ps.ProductCategoryKey = pc.ProductCategoryKey
ORDER BY d.FullDateAlternateKey DESC, f.SalesOrderNumber, f.SalesOrderLineNumber;
GO
