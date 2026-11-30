import pandas as pd


def transform_data(raw_data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """
    Transforma los DataFrames crudos del OLTP en las tablas de dimensiones y
    tablas de hechos del modelo dimensional (Copo de Nieve).

    Parámetros:
        raw_data (dict[str, pd.DataFrame]): Datos crudos provenientes de extract.py.

    Retorna:
        dict[str, pd.DataFrame]: Diccionario con las dimensiones y tablas de hechos listas para cargar.
    """
    # Diccionario donde almacenaremos las tablas ya limpias y modeladas
    transformed = {}

    # -------------------------------------------------------------------------
    # 1. CONSTRUCCIÓN DE DIMENSIONES (Ejemplo inicial con DimProductCategory)
    # -------------------------------------------------------------------------
    # Seleccionamos solo las columnas necesarias y las renombramos según el modelo dimensional
    transformed["DimProductCategory"] = raw_data["categories"][
        ["ProductCategoryID", "Name"]
    ].rename(
        columns={
            "ProductCategoryID": "ProductCategoryKey",
            "Name": "EnglishProductCategoryName",
        }
    )

    # Construir aquí el resto de dimensiones:
    # - Compartidas: DimDate, DimProduct, DimPromotion, DimCurrency, DimSalesTerritory
    # - Específicas: DimCustomer, DimReseller, DimEmployee
    # - Jerarquías: DimProductSubcategory, DimGeography

    # -------------------------------------------------------------------------
    # 2. CONSTRUCCIÓN DE TABLAS DE HECHOS
    # -------------------------------------------------------------------------
    # Unimos el encabezado del pedido con su detalle para lograr la granularidad requerida:
    # una fila por cada línea de producto dentro de una orden (SalesOrderNumber + SalesOrderLineNumber)
    orders = pd.merge(
        raw_data["sales_header"],
        raw_data["sales_detail"],
        on="SalesOrderID",
        how="inner",
        validate="one_to_many",
    )

    # Separamos los pedidos según el canal de venta usando la bandera OnlineOrderFlag:
    # - True (1): Venta directa por Internet -> Alimenta FactInternetSales
    # - False (0): Venta indirecta a revendedores -> Alimenta FactResellerSales
    internet_orders = orders[orders["OnlineOrderFlag"] == True].copy()
    reseller_orders = orders[orders["OnlineOrderFlag"] == False].copy()

    # Reemplazar los IDs operacionales por las llaves subrogadas (*Key) haciendo merge
    # con las dimensiones ya construidas y calcular/seleccionar las 10 medidas de negocio.

    transformed["FactInternetSales"] = internet_orders
    transformed["FactResellerSales"] = reseller_orders

    print("[TRANSFORM] Transformación de dimensiones y hechos completada.")
    return transformed