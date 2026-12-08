-- =============================================================================
-- Script DDL: AdventureWorks Datamarts (Internet Sales & Reseller Sales)
-- Modelo Dimensional Copo de Nieve (11 Dimensiones + 2 Tablas de Hechos)
-- =============================================================================
-- 1. Crear la base de datos destino si no existe
IF DB_ID(N'AdventureWorks_Datamarts') IS NULL
    BEGIN
        CREATE DATABASE AdventureWorks_Datamarts;
    END


GO
USE AdventureWorks_Datamarts;


GO
-- =============================================================================
-- 2. Limpieza segura (en orden inverso de llaves foráneas) para poder re-ejecutar
-- =============================================================================
DROP TABLE IF EXISTS dbo.FactInternetSales;

DROP TABLE IF EXISTS dbo.FactResellerSales;

DROP TABLE IF EXISTS dbo.DimCustomer;

DROP TABLE IF EXISTS dbo.DimReseller;

DROP TABLE IF EXISTS dbo.DimEmployee;

DROP TABLE IF EXISTS dbo.DimGeography;

DROP TABLE IF EXISTS dbo.DimProduct;

DROP TABLE IF EXISTS dbo.DimProductSubcategory;

DROP TABLE IF EXISTS dbo.DimProductCategory;

DROP TABLE IF EXISTS dbo.DimSalesTerritory;

DROP TABLE IF EXISTS dbo.DimPromotion;

DROP TABLE IF EXISTS dbo.DimCurrency;

DROP TABLE IF EXISTS dbo.DimDate;


GO
-- =============================================================================
-- 3. DIMENSIONES INDEPENDIENTES (Sin llaves foráneas)
-- =============================================================================
-- DimDate: Permite análisis por año, semestre, trimestre, mes y día
CREATE TABLE dbo.DimDate (
    DateKey              INT           NOT NULL, -- Formato YYYYMMDD (ej. 20110531)
    FullDateAlternateKey DATE          NOT NULL,
    DayNumberOfWeek      TINYINT       NOT NULL,
    EnglishDayNameOfWeek NVARCHAR (15) NOT NULL,
    SpanishDayNameOfWeek NVARCHAR (15) NOT NULL,
    DayNumberOfMonth     TINYINT       NOT NULL,
    DayNumberOfYear      SMALLINT      NOT NULL,
    WeekNumberOfYear     TINYINT       NOT NULL,
    EnglishMonthName     NVARCHAR (15) NOT NULL,
    SpanishMonthName     NVARCHAR (15) NOT NULL,
    MonthNumberOfYear    TINYINT       NOT NULL,
    CalendarQuarter      TINYINT       NOT NULL, -- 1 a 4
    CalendarYear         SMALLINT      NOT NULL,
    CalendarSemester     TINYINT       NOT NULL, -- 1 o 2
    FiscalQuarter        TINYINT       NOT NULL,
    FiscalYear           SMALLINT      NOT NULL,
    FiscalSemester       TINYINT       NOT NULL,
    CONSTRAINT PK_DimDate PRIMARY KEY CLUSTERED (DateKey)
);


GO
-- DimCurrency: Catálogo de monedas
CREATE TABLE dbo.DimCurrency (
    CurrencyKey          INT           NOT NULL,
    CurrencyAlternateKey NCHAR (3)     NOT NULL,
    CurrencyName         NVARCHAR (50) NOT NULL,
    CONSTRAINT PK_DimCurrency PRIMARY KEY CLUSTERED (CurrencyKey),
    CONSTRAINT UQ_DimCurrency_AlternateKey UNIQUE (CurrencyAlternateKey)
);


GO
-- DimPromotion: Promociones y ofertas especiales
CREATE TABLE dbo.DimPromotion (
    PromotionKey             INT            NOT NULL,
    PromotionAlternateKey    INT            NOT NULL,
    EnglishPromotionName     NVARCHAR (255) NOT NULL,
    DiscountPct              FLOAT          NOT NULL,
    EnglishPromotionType     NVARCHAR (50)  NOT NULL,
    EnglishPromotionCategory NVARCHAR (50)  NOT NULL,
    StartDate                DATETIME       NOT NULL,
    EndDate                  DATETIME       NULL,
    MinQty                   INT            NOT NULL,
    MaxQty                   INT            NULL,
    CONSTRAINT PK_DimPromotion PRIMARY KEY CLUSTERED (PromotionKey)
);


GO
-- DimSalesTerritory: Territorios y países de venta (compartida)
CREATE TABLE dbo.DimSalesTerritory (
    SalesTerritoryKey          INT           NOT NULL,
    SalesTerritoryAlternateKey INT           NOT NULL,
    SalesTerritoryRegion       NVARCHAR (50) NOT NULL,
    SalesTerritoryCountry      NVARCHAR (50) NOT NULL,
    SalesTerritoryGroup        NVARCHAR (50) NOT NULL,
    CONSTRAINT PK_DimSalesTerritory PRIMARY KEY CLUSTERED (SalesTerritoryKey)
);


GO
-- DimProductCategory: Nivel superior de jerarquía de producto (Copo de Nieve)
CREATE TABLE dbo.DimProductCategory (
    ProductCategoryKey          INT           NOT NULL,
    ProductCategoryAlternateKey INT           NOT NULL,
    EnglishProductCategoryName  NVARCHAR (50) NOT NULL,
    CONSTRAINT PK_DimProductCategory PRIMARY KEY CLUSTERED (ProductCategoryKey)
);


GO
-- =============================================================================
-- 4. DIMENSIONES JERÁRQUICAS / DEPENDIENTES (Copo de Nieve)
-- =============================================================================
-- DimProductSubcategory -> DimProductCategory
CREATE TABLE dbo.DimProductSubcategory (
    ProductSubcategoryKey          INT           NOT NULL,
    ProductSubcategoryAlternateKey INT           NOT NULL,
    EnglishProductSubcategoryName  NVARCHAR (50) NOT NULL,
    ProductCategoryKey             INT           NOT NULL,
    CONSTRAINT PK_DimProductSubcategory PRIMARY KEY CLUSTERED (ProductSubcategoryKey),
    CONSTRAINT FK_DimProductSubcategory_DimProductCategory FOREIGN KEY (ProductCategoryKey) REFERENCES dbo.DimProductCategory (ProductCategoryKey)
);


GO
-- DimProduct -> DimProductSubcategory
CREATE TABLE dbo.DimProduct (
    ProductKey            INT           NOT NULL,
    ProductAlternateKey   NVARCHAR (25) NOT NULL,
    ProductSubcategoryKey INT           NULL, -- Algunos productos OLTP no tienen subcategoría
    EnglishProductName    NVARCHAR (50) NOT NULL,
    StandardCost          MONEY         NULL,
    FinishedGoodsFlag     BIT           NOT NULL,
    Color                 NVARCHAR (15) NULL,
    SafetyStockLevel      SMALLINT      NULL,
    ReorderPoint          SMALLINT      NULL,
    ListPrice             MONEY         NULL,
    Size                  NVARCHAR (50) NULL,
    [Weight]              FLOAT         NULL,
    DaysToManufacture     INT           NULL,
    ProductLine           NCHAR (2)     NULL,
    Class                 NCHAR (2)     NULL,
    Style                 NCHAR (2)     NULL,
    ModelName             NVARCHAR (50) NULL,
    StartDate             DATETIME      NULL,
    EndDate               DATETIME      NULL,
    [Status]              NVARCHAR (15) NULL,
    CONSTRAINT PK_DimProduct PRIMARY KEY CLUSTERED (ProductKey),
    CONSTRAINT FK_DimProduct_DimProductSubcategory FOREIGN KEY (ProductSubcategoryKey) REFERENCES dbo.DimProductSubcategory (ProductSubcategoryKey)
);


GO
-- DimGeography -> DimSalesTerritory (País, Estado/Provincia, Ciudad para sucursales y clientes)
CREATE TABLE dbo.DimGeography (
    GeographyKey             INT           NOT NULL,
    City                     NVARCHAR (30) NULL,
    StateProvinceCode        NVARCHAR (3)  NULL,
    StateProvinceName        NVARCHAR (50) NULL,
    CountryRegionCode        NVARCHAR (3)  NULL,
    EnglishCountryRegionName NVARCHAR (50) NULL,
    PostalCode               NVARCHAR (15) NULL,
    SalesTerritoryKey        INT           NULL,
    CONSTRAINT PK_DimGeography PRIMARY KEY CLUSTERED (GeographyKey),
    CONSTRAINT FK_DimGeography_DimSalesTerritory FOREIGN KEY (SalesTerritoryKey) REFERENCES dbo.DimSalesTerritory (SalesTerritoryKey)
);


GO
-- DimCustomer -> DimGeography (Específica de Internet Sales)
CREATE TABLE dbo.DimCustomer (
    CustomerKey          INT            NOT NULL,
    GeographyKey         INT            NULL,
    CustomerAlternateKey NVARCHAR (15)  NOT NULL,
    Title                NVARCHAR (8)   NULL,
    FirstName            NVARCHAR (50)  NULL,
    MiddleName           NVARCHAR (50)  NULL,
    LastName             NVARCHAR (50)  NULL,
    BirthDate            DATE           NULL,
    MaritalStatus        NCHAR (1)      NULL,
    Gender               NVARCHAR (1)   NULL,
    EmailAddress         NVARCHAR (50)  NULL,
    YearlyIncome         MONEY          NULL,
    TotalChildren        TINYINT        NULL,
    NumberChildrenAtHome TINYINT        NULL,
    EnglishEducation     NVARCHAR (40)  NULL,
    EnglishOccupation    NVARCHAR (100) NULL,
    HouseOwnerFlag       NCHAR (1)      NULL,
    NumberCarsOwned      TINYINT        NULL,
    AddressLine1         NVARCHAR (120) NULL,
    DateFirstPurchase    DATE           NULL,
    CommuteDistance      NVARCHAR (15)  NULL,
    CONSTRAINT PK_DimCustomer PRIMARY KEY CLUSTERED (CustomerKey),
    CONSTRAINT FK_DimCustomer_DimGeography FOREIGN KEY (GeographyKey) REFERENCES dbo.DimGeography (GeographyKey)
);


GO
-- DimReseller -> DimGeography (Sucursales / Tiendas revendedoras - Específica de Reseller Sales)
CREATE TABLE dbo.DimReseller (
    ResellerKey          INT            NOT NULL,
    GeographyKey         INT            NULL,
    ResellerAlternateKey NVARCHAR (15)  NOT NULL,
    ResellerName         NVARCHAR (50)  NOT NULL, -- Nombre de la sucursal / tienda
    BusinessType         NVARCHAR (50)  NULL,
    NumberEmployees      INT            NULL,
    FirstOrderYear       INT            NULL,
    LastOrderYear        INT            NULL,
    AddressLine1         NVARCHAR (120) NULL,
    AnnualSales          MONEY          NULL,
    AnnualRevenue        MONEY          NULL,
    YearOpened           INT            NULL,
    CONSTRAINT PK_DimReseller PRIMARY KEY CLUSTERED (ResellerKey),
    CONSTRAINT FK_DimReseller_DimGeography FOREIGN KEY (GeographyKey) REFERENCES dbo.DimGeography (GeographyKey)
);


GO
-- DimEmployee -> DimSalesTerritory + jerarquía recursiva ParentEmployeeKey (SCD Tipo 2)
CREATE TABLE dbo.DimEmployee (
    EmployeeKey                    INT           NOT NULL,
    ParentEmployeeKey              INT           NULL,
    SalesTerritoryKey              INT           NULL,
    EmployeeNationalIDAlternateKey NVARCHAR (15) NULL,
    FirstName                      NVARCHAR (50) NOT NULL,
    MiddleName                     NVARCHAR (50) NULL,
    LastName                       NVARCHAR (50) NOT NULL,
    Title                          NVARCHAR (50) NULL,
    DepartmentName                 NVARCHAR (50) NULL,
    HireDate                       DATE          NULL,
    BirthDate                      DATE          NULL,
    EmailAddress                   NVARCHAR (50) NULL,
    MaritalStatus                  NCHAR (1)     NULL,
    Gender                         NCHAR (1)     NULL,
    SalariedFlag                   BIT           NULL,
    CurrentFlag                    BIT           NOT NULL,
    SalesPersonFlag                BIT           NOT NULL,
    StartDate                      DATE          NOT NULL,
    EndDate                        DATE          NULL,
    [Status]                       NVARCHAR (15) NULL,
    CONSTRAINT PK_DimEmployee PRIMARY KEY CLUSTERED (EmployeeKey),
    CONSTRAINT FK_DimEmployee_DimEmployee FOREIGN KEY (ParentEmployeeKey) REFERENCES dbo.DimEmployee (EmployeeKey),
    CONSTRAINT FK_DimEmployee_DimSalesTerritory FOREIGN KEY (SalesTerritoryKey) REFERENCES dbo.DimSalesTerritory (SalesTerritoryKey)
);


GO
-- =============================================================================
-- 5. TABLAS DE HECHOS (Granularidad: SalesOrderNumber + SalesOrderLineNumber)
-- =============================================================================
-- FactInternetSales: Ventas directas por Internet (OnlineOrderFlag = 1)
CREATE TABLE dbo.FactInternetSales (
    ProductKey           INT           NOT NULL,
    OrderDateKey         INT           NOT NULL,
    DueDateKey           INT           NOT NULL,
    ShipDateKey          INT           NOT NULL,
    CustomerKey          INT           NOT NULL,
    PromotionKey         INT           NOT NULL,
    CurrencyKey          INT           NOT NULL,
    SalesTerritoryKey    INT           NOT NULL,
    SalesOrderNumber     NVARCHAR (20) NOT NULL,
    SalesOrderLineNumber SMALLINT      NOT NULL,
    RevisionNumber       TINYINT       NOT NULL,
    -- 10 Medidas de negocio
    OrderQuantity        SMALLINT      NOT NULL,
    UnitPrice            MONEY         NOT NULL,
    ExtendedAmount       MONEY         NOT NULL,
    UnitPriceDiscountPct FLOAT         NOT NULL,
    DiscountAmount       FLOAT         NOT NULL,
    ProductStandardCost  MONEY         NOT NULL,
    TotalProductCost     MONEY         NOT NULL,
    SalesAmount          MONEY         NOT NULL,
    TaxAmt               MONEY         NOT NULL,
    Freight              MONEY         NOT NULL,
    CONSTRAINT PK_FactInternetSales PRIMARY KEY CLUSTERED (SalesOrderNumber, SalesOrderLineNumber),
    CONSTRAINT FK_FactInternetSales_DimProduct FOREIGN KEY (ProductKey) REFERENCES dbo.DimProduct (ProductKey),
    CONSTRAINT FK_FactInternetSales_DimDate_OrderDate FOREIGN KEY (OrderDateKey) REFERENCES dbo.DimDate (DateKey),
    CONSTRAINT FK_FactInternetSales_DimDate_DueDate FOREIGN KEY (DueDateKey) REFERENCES dbo.DimDate (DateKey),
    CONSTRAINT FK_FactInternetSales_DimDate_ShipDate FOREIGN KEY (ShipDateKey) REFERENCES dbo.DimDate (DateKey),
    CONSTRAINT FK_FactInternetSales_DimCustomer FOREIGN KEY (CustomerKey) REFERENCES dbo.DimCustomer (CustomerKey),
    CONSTRAINT FK_FactInternetSales_DimPromotion FOREIGN KEY (PromotionKey) REFERENCES dbo.DimPromotion (PromotionKey),
    CONSTRAINT FK_FactInternetSales_DimCurrency FOREIGN KEY (CurrencyKey) REFERENCES dbo.DimCurrency (CurrencyKey),
    CONSTRAINT FK_FactInternetSales_DimSalesTerritory FOREIGN KEY (SalesTerritoryKey) REFERENCES dbo.DimSalesTerritory (SalesTerritoryKey)
);


GO
-- FactResellerSales: Ventas indirectas a revendedores / sucursales (OnlineOrderFlag = 0)
CREATE TABLE dbo.FactResellerSales (
    ProductKey           INT           NOT NULL,
    OrderDateKey         INT           NOT NULL,
    DueDateKey           INT           NOT NULL,
    ShipDateKey          INT           NOT NULL,
    ResellerKey          INT           NOT NULL,
    EmployeeKey          INT           NOT NULL,
    PromotionKey         INT           NOT NULL,
    CurrencyKey          INT           NOT NULL,
    SalesTerritoryKey    INT           NOT NULL,
    SalesOrderNumber     NVARCHAR (20) NOT NULL,
    SalesOrderLineNumber SMALLINT      NOT NULL,
    RevisionNumber       TINYINT       NOT NULL,
    -- 10 Medidas de negocio
    OrderQuantity        SMALLINT      NOT NULL,
    UnitPrice            MONEY         NOT NULL,
    ExtendedAmount       MONEY         NOT NULL,
    UnitPriceDiscountPct FLOAT         NOT NULL,
    DiscountAmount       FLOAT         NOT NULL,
    ProductStandardCost  MONEY         NOT NULL,
    TotalProductCost     MONEY         NOT NULL,
    SalesAmount          MONEY         NOT NULL,
    TaxAmt               MONEY         NOT NULL,
    Freight              MONEY         NOT NULL,
    CONSTRAINT PK_FactResellerSales PRIMARY KEY CLUSTERED (SalesOrderNumber, SalesOrderLineNumber),
    CONSTRAINT FK_FactResellerSales_DimProduct FOREIGN KEY (ProductKey) REFERENCES dbo.DimProduct (ProductKey),
    CONSTRAINT FK_FactResellerSales_DimDate_OrderDate FOREIGN KEY (OrderDateKey) REFERENCES dbo.DimDate (DateKey),
    CONSTRAINT FK_FactResellerSales_DimDate_DueDate FOREIGN KEY (DueDateKey) REFERENCES dbo.DimDate (DateKey),
    CONSTRAINT FK_FactResellerSales_DimDate_ShipDate FOREIGN KEY (ShipDateKey) REFERENCES dbo.DimDate (DateKey),
    CONSTRAINT FK_FactResellerSales_DimReseller FOREIGN KEY (ResellerKey) REFERENCES dbo.DimReseller (ResellerKey),
    CONSTRAINT FK_FactResellerSales_DimEmployee FOREIGN KEY (EmployeeKey) REFERENCES dbo.DimEmployee (EmployeeKey),
    CONSTRAINT FK_FactResellerSales_DimPromotion FOREIGN KEY (PromotionKey) REFERENCES dbo.DimPromotion (PromotionKey),
    CONSTRAINT FK_FactResellerSales_DimCurrency FOREIGN KEY (CurrencyKey) REFERENCES dbo.DimCurrency (CurrencyKey),
    CONSTRAINT FK_FactResellerSales_DimSalesTerritory FOREIGN KEY (SalesTerritoryKey) REFERENCES dbo.DimSalesTerritory (SalesTerritoryKey)
);


GO
PRINT 'Esquema AdventureWorks_Datamarts creado correctamente (11 dimensiones + 2 tablas de hechos).';