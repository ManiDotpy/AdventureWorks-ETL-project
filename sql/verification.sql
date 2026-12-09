-- Verificación de datos nulos en llaves foraneas de las tablas de hechos
SELECT
    SUM(CASE WHEN ProductKey IS NULL THEN 1 ELSE 0 END)        AS NullProduct,
    SUM(CASE WHEN CustomerKey IS NULL THEN 1 ELSE 0 END)       AS NullCustomer,
    SUM(CASE WHEN PromotionKey IS NULL THEN 1 ELSE 0 END)      AS NullPromotion,
    SUM(CASE WHEN CurrencyKey IS NULL THEN 1 ELSE 0 END)       AS NullCurrency,
    SUM(CASE WHEN SalesTerritoryKey IS NULL THEN 1 ELSE 0 END) AS NullTerritory
FROM AdventureWorks_Datamarts.dbo.FactInternetSales;

--Coherencia de fechas entre las bases de datos
SELECT COUNT(*) AS FilasInconsistentes
FROM AdventureWorks_Datamarts.dbo.FactInternetSales
WHERE OrderQuantity <= 0
   OR SalesAmount < 0
   OR ShipDateKey < OrderDateKey
   OR ABS(ExtendedAmount - (OrderQuantity * UnitPrice)) > 0.01;

--Comprobación de parseo

SELECT
    COUNT(*) AS TotalClientes,
    SUM(CASE WHEN Gender IS NULL THEN 1 ELSE 0 END)       AS SinGender,
    SUM(CASE WHEN YearlyIncome IS NULL THEN 1 ELSE 0 END) AS SinIngreso
FROM AdventureWorks_Datamarts.dbo.DimCustomer;

--Comparación pedido por pedido de datos para comprobar la exactitud 

SELECT h.SalesOrderNumber,
       h.TaxAmt AS Tax_OLTP,
       ROUND(SUM(f.TaxAmt), 2) AS Tax_ETL
FROM AdventureWorks2025.Sales.SalesOrderHeader h
JOIN (
    SELECT SalesOrderNumber, TaxAmt FROM AdventureWorks_Datamarts.dbo.FactInternetSales
    UNION ALL
    SELECT SalesOrderNumber, TaxAmt FROM AdventureWorks_Datamarts.dbo.FactResellerSales
) f ON h.SalesOrderNumber = f.SalesOrderNumber
GROUP BY h.SalesOrderNumber, h.TaxAmt
HAVING ABS(h.TaxAmt - SUM(f.TaxAmt)) > 0.05;
-- Si devuelve una tabla vacia es porque todo quedo bien