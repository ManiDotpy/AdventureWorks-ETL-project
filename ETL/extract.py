import pandas as pd
from sqlalchemy.engine import Engine


def extract_oltp_tables(
    oltp_engine: Engine, datamart: str = "all"
) -> dict[str, pd.DataFrame]:
    """
    Extrae las tablas necesarias desde la base de datos operacional (AdventureWorks OLTP)
    y las almacena en memoria como DataFrames de Pandas dentro de un diccionario.

    Parámetros:
        oltp_engine (Engine): Conexión activa de SQLAlchemy hacia la BD operacional.
        datamart (str): Datamart a extraer: 'all' (ambos), 'internet' o 'reseller'.

    Retorna:
        dict[str, pd.DataFrame]: Diccionario donde cada clave es un alias de la tabla
                                 y su valor es el DataFrame con los datos extraídos.
    """
    if datamart not in ("all", "internet", "reseller"):
        raise ValueError(f"Datamart inválido: {datamart}. Usa 'all', 'internet' o 'reseller'.")

    # Filtro opcional por canal de venta según el datamart solicitado
    header_filter = ""
    detail_join_filter = ""
    if datamart == "internet":
        header_filter = " WHERE OnlineOrderFlag = 1"
        detail_join_filter = (
            " INNER JOIN Sales.SalesOrderHeader h ON d.SalesOrderID = h.SalesOrderID"
            " WHERE h.OnlineOrderFlag = 1"
        )
    elif datamart == "reseller":
        header_filter = " WHERE OnlineOrderFlag = 0"
        detail_join_filter = (
            " INNER JOIN Sales.SalesOrderHeader h ON d.SalesOrderID = h.SalesOrderID"
            " WHERE h.OnlineOrderFlag = 0"
        )

    # Consultas compartidas (dimensiones conformadas + pedidos)
    # Se seleccionan columnas explícitas para evitar tipos CLR no soportados por ODBC
    # (como geography en Person.Address o hierarchyid en HumanResources.Employee)
    queries: dict[str, str] = {
        "sales_header": (
            "SELECT SalesOrderID, RevisionNumber, OrderDate, DueDate, ShipDate, "
            "OnlineOrderFlag, SalesOrderNumber, CustomerID, SalesPersonID, TerritoryID, "
            "BillToAddressID, ShipToAddressID, CurrencyRateID, SubTotal, TaxAmt, Freight "
            f"FROM Sales.SalesOrderHeader{header_filter}"
        ),
        "sales_detail": (
            "SELECT d.SalesOrderID, d.SalesOrderDetailID, d.OrderQty, d.ProductID, "
            "d.SpecialOfferID, d.UnitPrice, d.UnitPriceDiscount, d.LineTotal "
            f"FROM Sales.SalesOrderDetail d{detail_join_filter}"
        ),
        "products": (
            "SELECT ProductID, Name, ProductNumber, FinishedGoodsFlag, Color, "
            "SafetyStockLevel, ReorderPoint, StandardCost, ListPrice, Size, [Weight], "
            "DaysToManufacture, ProductLine, Class, Style, ProductSubcategoryID, "
            "ProductModelID, SellStartDate, SellEndDate "
            "FROM Production.Product"
        ),
        "product_cost_history": (
            "SELECT ProductID, StartDate, EndDate, StandardCost "
            "FROM Production.ProductCostHistory"
        ),
        "product_list_price_history": (
            "SELECT ProductID, StartDate, EndDate, ListPrice "
            "FROM Production.ProductListPriceHistory"
        ),
        "product_models": "SELECT ProductModelID, Name FROM Production.ProductModel",
        "subcategories": (
            "SELECT ProductSubcategoryID, ProductCategoryID, Name "
            "FROM Production.ProductSubcategory"
        ),
        "categories": "SELECT ProductCategoryID, Name FROM Production.ProductCategory",
        "territories": (
            "SELECT TerritoryID, Name, CountryRegionCode, [Group] "
            "FROM Sales.SalesTerritory"
        ),
        "special_offers": (
            "SELECT SpecialOfferID, Description, DiscountPct, Type, Category, "
            "StartDate, EndDate, MinQty, MaxQty "
            "FROM Sales.SpecialOffer"
        ),
        "currencies": "SELECT CurrencyCode, Name FROM Sales.Currency",
        "currency_rates": (
            "SELECT CurrencyRateID, CurrencyRateDate, FromCurrencyCode, ToCurrencyCode, "
            "AverageRate, EndOfDayRate "
            "FROM Sales.CurrencyRate"
        ),
        "customers": (
            "SELECT CustomerID, PersonID, StoreID, TerritoryID, AccountNumber "
            "FROM Sales.Customer"
        ),
        "addresses": (
            "SELECT AddressID, AddressLine1, City, StateProvinceID, PostalCode "
            "FROM Person.Address"
        ),
        "business_entity_addresses": (
            "SELECT BusinessEntityID, AddressID, AddressTypeID "
            "FROM Person.BusinessEntityAddress"
        ),
        "state_provinces": (
            "SELECT StateProvinceID, StateProvinceCode, CountryRegionCode, Name, TerritoryID "
            "FROM Person.StateProvince"
        ),
        "country_regions": "SELECT CountryRegionCode, Name FROM Person.CountryRegion",
        "persons": (
            "SELECT BusinessEntityID, PersonType, Title, FirstName, MiddleName, LastName, "
            "CAST(Demographics AS NVARCHAR(MAX)) AS Demographics "
            "FROM Person.Person"
        ),
        "email_addresses": (
            "SELECT BusinessEntityID, EmailAddress FROM Person.EmailAddress"
        ),
    }

    # Tablas exclusivas del datamart de Revendedores (Sucursales y Empleados)
    if datamart in ("all", "reseller"):
        queries["stores"] = (
            "SELECT BusinessEntityID, Name, SalesPersonID, "
            "CAST(Demographics AS NVARCHAR(MAX)) AS Demographics "
            "FROM Sales.Store"
        )
        queries["employees"] = (
            "SELECT BusinessEntityID, NationalIDNumber, JobTitle, BirthDate, "
            "MaritalStatus, Gender, HireDate, SalariedFlag, CurrentFlag, "
            "ISNULL(OrganizationNode.ToString(), '/') AS OrganizationPath "
            "FROM HumanResources.Employee"
        )
        queries["employee_dept_history"] = (
            "SELECT BusinessEntityID, DepartmentID, StartDate, EndDate "
            "FROM HumanResources.EmployeeDepartmentHistory"
        )
        queries["departments"] = (
            "SELECT DepartmentID, Name AS DepartmentName "
            "FROM HumanResources.Department"
        )
        queries["sales_persons"] = (
            "SELECT BusinessEntityID, TerritoryID FROM Sales.SalesPerson"
        )

    extracted_data: dict[str, pd.DataFrame] = {}

    for table_name, query in queries.items():
        extracted_data[table_name] = pd.read_sql(query, oltp_engine)
        print(f"[EXTRACT] {table_name}: {len(extracted_data[table_name])} filas extraídas.")

    return extracted_data
