-- =============================================================================
-- Script de Comparación: AdventureWorks_Datamarts (Nuestro ETL)
--                    vs. AdventureWorksDW2025 (DW Oficial de Microsoft)
--
-- Como ambas bases de datos están en el mismo servidor (localhost,1433 en Docker
-- o localhost\SQLEXPRESS local), SQL Server permite compararlas directamente en
-- una misma consulta usando nombres completos: BaseDeDatos.dbo.Tabla
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Comparación de conteo de filas (Dimensiones y Tablas de Hechos)
-- -----------------------------------------------------------------------------
WITH Nuestro AS (
    SELECT 'DimDate'               AS Tabla, COUNT(*) AS Filas FROM AdventureWorks_Datamarts.dbo.DimDate
    UNION ALL SELECT 'DimCurrency',           COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimCurrency
    UNION ALL SELECT 'DimPromotion',          COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimPromotion
    UNION ALL SELECT 'DimSalesTerritory',     COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimSalesTerritory
    UNION ALL SELECT 'DimProductCategory',    COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimProductCategory
    UNION ALL SELECT 'DimProductSubcategory', COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimProductSubcategory
    UNION ALL SELECT 'DimProduct',            COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimProduct
    UNION ALL SELECT 'DimGeography',          COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimGeography
    UNION ALL SELECT 'DimCustomer',           COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimCustomer
    UNION ALL SELECT 'DimReseller',           COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimReseller
    UNION ALL SELECT 'DimEmployee',           COUNT(*) FROM AdventureWorks_Datamarts.dbo.DimEmployee
    UNION ALL SELECT 'FactInternetSales',     COUNT(*) FROM AdventureWorks_Datamarts.dbo.FactInternetSales
    UNION ALL SELECT 'FactResellerSales',     COUNT(*) FROM AdventureWorks_Datamarts.dbo.FactResellerSales
),
Oficial AS (
    SELECT 'DimDate'               AS Tabla, COUNT(*) AS Filas FROM AdventureWorksDW2025.dbo.DimDate
    UNION ALL SELECT 'DimCurrency',           COUNT(*) FROM AdventureWorksDW2025.dbo.DimCurrency
    UNION ALL SELECT 'DimPromotion',          COUNT(*) FROM AdventureWorksDW2025.dbo.DimPromotion
    UNION ALL SELECT 'DimSalesTerritory',     COUNT(*) FROM AdventureWorksDW2025.dbo.DimSalesTerritory
    UNION ALL SELECT 'DimProductCategory',    COUNT(*) FROM AdventureWorksDW2025.dbo.DimProductCategory
    UNION ALL SELECT 'DimProductSubcategory', COUNT(*) FROM AdventureWorksDW2025.dbo.DimProductSubcategory
    UNION ALL SELECT 'DimProduct',            COUNT(*) FROM AdventureWorksDW2025.dbo.DimProduct
    UNION ALL SELECT 'DimGeography',          COUNT(*) FROM AdventureWorksDW2025.dbo.DimGeography
    UNION ALL SELECT 'DimCustomer',           COUNT(*) FROM AdventureWorksDW2025.dbo.DimCustomer
    UNION ALL SELECT 'DimReseller',           COUNT(*) FROM AdventureWorksDW2025.dbo.DimReseller
    UNION ALL SELECT 'DimEmployee',           COUNT(*) FROM AdventureWorksDW2025.dbo.DimEmployee
    UNION ALL SELECT 'FactInternetSales',     COUNT(*) FROM AdventureWorksDW2025.dbo.FactInternetSales
    UNION ALL SELECT 'FactResellerSales',     COUNT(*) FROM AdventureWorksDW2025.dbo.FactResellerSales
)
SELECT
    n.Tabla,
    n.Filas               AS Filas_NuestroETL,
    o.Filas               AS Filas_DW_Oficial,
    n.Filas - o.Filas     AS Diferencia
FROM Nuestro n
INNER JOIN Oficial o ON n.Tabla = o.Tabla;
GO

-- -----------------------------------------------------------------------------
-- 2. Comparación global de medidas en FactInternetSales y FactResellerSales
-- -----------------------------------------------------------------------------
SELECT
    'FactInternetSales'                 AS TablaHechos,
    'Nuestro ETL'                       AS Origen,
    COUNT(*)                            AS Filas,
    SUM(OrderQuantity)                  AS TotalUnidades,
    ROUND(SUM(SalesAmount), 2)          AS TotalVentas,
    ROUND(SUM(DiscountAmount), 2)       AS TotalDescuentos,
    ROUND(SUM(TotalProductCost), 2)     AS TotalCosto,
    ROUND(SUM(TaxAmt), 2)               AS TotalImpuestos,
    ROUND(SUM(Freight), 2)              AS TotalFlete
FROM AdventureWorks_Datamarts.dbo.FactInternetSales
UNION ALL
SELECT
    'FactInternetSales',
    'DW Oficial',
    COUNT(*),
    SUM(OrderQuantity),
    ROUND(SUM(SalesAmount), 2),
    ROUND(SUM(DiscountAmount), 2),
    ROUND(SUM(TotalProductCost), 2),
    ROUND(SUM(TaxAmt), 2),
    ROUND(SUM(Freight), 2)
FROM AdventureWorksDW2025.dbo.FactInternetSales
UNION ALL
SELECT
    'FactResellerSales',
    'Nuestro ETL',
    COUNT(*),
    SUM(OrderQuantity),
    ROUND(SUM(SalesAmount), 2),
    ROUND(SUM(DiscountAmount), 2),
    ROUND(SUM(TotalProductCost), 2),
    ROUND(SUM(TaxAmt), 2),
    ROUND(SUM(Freight), 2)
FROM AdventureWorks_Datamarts.dbo.FactResellerSales
UNION ALL
SELECT
    'FactResellerSales',
    'DW Oficial',
    COUNT(*),
    SUM(OrderQuantity),
    ROUND(SUM(SalesAmount), 2),
    ROUND(SUM(DiscountAmount), 2),
    ROUND(SUM(TotalProductCost), 2),
    ROUND(SUM(TaxAmt), 2),
    ROUND(SUM(Freight), 2)
FROM AdventureWorksDW2025.dbo.FactResellerSales;
GO

-- -----------------------------------------------------------------------------
-- 3. Comparación de Ventas por Año (Internet Sales)
-- -----------------------------------------------------------------------------
WITH NuestroAnio AS (
    SELECT d.CalendarYear AS [Año], COUNT(*) AS Filas, ROUND(SUM(f.SalesAmount), 2) AS Ventas
    FROM AdventureWorks_Datamarts.dbo.FactInternetSales f
    INNER JOIN AdventureWorks_Datamarts.dbo.DimDate d ON f.OrderDateKey = d.DateKey
    GROUP BY d.CalendarYear
),
OficialAnio AS (
    SELECT d.CalendarYear AS [Año], COUNT(*) AS Filas, ROUND(SUM(f.SalesAmount), 2) AS Ventas
    FROM AdventureWorksDW2025.dbo.FactInternetSales f
    INNER JOIN AdventureWorksDW2025.dbo.DimDate d ON f.OrderDateKey = d.DateKey
    GROUP BY d.CalendarYear
)
SELECT
    COALESCE(n.[Año], o.[Año])           AS [Año],
    CASE
        WHEN n.[Año] IS NULL THEN 'Solo en DW Oficial (fechas antiguas 2010-2014)'
        WHEN o.[Año] IS NULL THEN 'Solo en Nuestro ETL (fechas OLTP 2022-2025)'
        ELSE 'Ambos'
    END                                  AS NotaCalendario,
    n.Filas                              AS Filas_NuestroETL,
    o.Filas                              AS Filas_DW_Oficial,
    n.Ventas                             AS Ventas_NuestroETL,
    o.Ventas                             AS Ventas_DW_Oficial
FROM NuestroAnio n
FULL OUTER JOIN OficialAnio o ON n.[Año] = o.[Año]
ORDER BY [Año];
GO

-- -----------------------------------------------------------------------------
-- 4. Comparación de Ventas por Año (Reseller Sales)
-- -----------------------------------------------------------------------------
WITH NuestroAnio AS (
    SELECT d.CalendarYear AS [Año], COUNT(*) AS Filas, ROUND(SUM(f.SalesAmount), 2) AS Ventas
    FROM AdventureWorks_Datamarts.dbo.FactResellerSales f
    INNER JOIN AdventureWorks_Datamarts.dbo.DimDate d ON f.OrderDateKey = d.DateKey
    GROUP BY d.CalendarYear
),
OficialAnio AS (
    SELECT d.CalendarYear AS [Año], COUNT(*) AS Filas, ROUND(SUM(f.SalesAmount), 2) AS Ventas
    FROM AdventureWorksDW2025.dbo.FactResellerSales f
    INNER JOIN AdventureWorksDW2025.dbo.DimDate d ON f.OrderDateKey = d.DateKey
    GROUP BY d.CalendarYear
)
SELECT
    COALESCE(n.[Año], o.[Año])           AS [Año],
    CASE
        WHEN n.[Año] IS NULL THEN 'Solo en DW Oficial (fechas antiguas 2010-2014)'
        WHEN o.[Año] IS NULL THEN 'Solo en Nuestro ETL (fechas OLTP 2022-2025)'
        ELSE 'Ambos'
    END                                  AS NotaCalendario,
    n.Filas                              AS Filas_NuestroETL,
    o.Filas                              AS Filas_DW_Oficial,
    n.Ventas                             AS Ventas_NuestroETL,
    o.Ventas                             AS Ventas_DW_Oficial
FROM NuestroAnio n
FULL OUTER JOIN OficialAnio o ON n.[Año] = o.[Año]
ORDER BY [Año];
GO

-- -----------------------------------------------------------------------------
-- 5. Diagnóstico: Líneas de Reseller Sales presentes en OLTP/Nuestro ETL
--    que el DW oficial de Microsoft excluyó históricamente (comparación por
--    SalesOrderNumber + SalesOrderLineNumber para detectar órdenes totales y parciales)
-- -----------------------------------------------------------------------------
SELECT
    n.SalesOrderNumber,
    d.FullDateAlternateKey       AS FechaPedido,
    COUNT(*)                     AS LineasFaltantesEnOficial,
    ROUND(SUM(n.SalesAmount), 2) AS TotalVentasFaltantes
FROM AdventureWorks_Datamarts.dbo.FactResellerSales n
INNER JOIN AdventureWorks_Datamarts.dbo.DimDate d ON n.OrderDateKey = d.DateKey
WHERE NOT EXISTS (
    SELECT 1
    FROM AdventureWorksDW2025.dbo.FactResellerSales o
    WHERE o.SalesOrderNumber = n.SalesOrderNumber
      AND o.SalesOrderLineNumber = n.SalesOrderLineNumber
)
GROUP BY n.SalesOrderNumber, d.FullDateAlternateKey
ORDER BY d.FullDateAlternateKey, n.SalesOrderNumber;
GO

-- -----------------------------------------------------------------------------
-- 6. Comparación de Ventas por Categoría de Producto (Internet Sales)
--    Demuestra coincidencia exacta al centavo por categoría
-- -----------------------------------------------------------------------------
WITH NuestroCat AS (
    SELECT
        pc.EnglishProductCategoryName AS [Categoría],
        COUNT(*)                      AS Filas,
        ROUND(SUM(f.SalesAmount), 2)  AS Ventas
    FROM AdventureWorks_Datamarts.dbo.FactInternetSales f
    INNER JOIN AdventureWorks_Datamarts.dbo.DimProduct p             ON f.ProductKey = p.ProductKey
    INNER JOIN AdventureWorks_Datamarts.dbo.DimProductSubcategory ps ON p.ProductSubcategoryKey = ps.ProductSubcategoryKey
    INNER JOIN AdventureWorks_Datamarts.dbo.DimProductCategory pc    ON ps.ProductCategoryKey = pc.ProductCategoryKey
    GROUP BY pc.EnglishProductCategoryName
),
OficialCat AS (
    SELECT
        pc.EnglishProductCategoryName AS [Categoría],
        COUNT(*)                      AS Filas,
        ROUND(SUM(f.SalesAmount), 2)  AS Ventas
    FROM AdventureWorksDW2025.dbo.FactInternetSales f
    INNER JOIN AdventureWorksDW2025.dbo.DimProduct p             ON f.ProductKey = p.ProductKey
    INNER JOIN AdventureWorksDW2025.dbo.DimProductSubcategory ps ON p.ProductSubcategoryKey = ps.ProductSubcategoryKey
    INNER JOIN AdventureWorksDW2025.dbo.DimProductCategory pc    ON ps.ProductCategoryKey = pc.ProductCategoryKey
    GROUP BY pc.EnglishProductCategoryName
)
SELECT
    n.[Categoría],
    n.Filas                       AS Filas_NuestroETL,
    o.Filas                       AS Filas_DW_Oficial,
    n.Ventas                      AS Ventas_NuestroETL,
    o.Ventas                      AS Ventas_DW_Oficial,
    ROUND(n.Ventas - o.Ventas, 2) AS DiferenciaVentas
FROM NuestroCat n
INNER JOIN OficialCat o ON n.[Categoría] = o.[Categoría]
ORDER BY n.Ventas DESC;
GO
