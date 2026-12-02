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
