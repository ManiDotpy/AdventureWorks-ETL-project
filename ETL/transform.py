import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd


ENGLISH_DAYS = {
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
    5: "Saturday",
    6: "Sunday",
}

SPANISH_DAYS = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
}

ENGLISH_MONTHS = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}

SPANISH_MONTHS = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}


def _to_date_key(series: pd.Series) -> pd.Series:
    """Convierte una serie de fechas a llave entera YYYYMMDD (ej. 20110531)."""
    dt = pd.to_datetime(series)
    return (dt.dt.year * 10000 + dt.dt.month * 100 + dt.dt.day).astype("int64")


def _parse_store_demographics(xml_text: str | None) -> dict:
    """Extrae BusinessType, NumberEmployees, AnnualSales, AnnualRevenue y YearOpened del XML de Sales.Store."""
    result = {
        "BusinessType": None,
        "NumberEmployees": None,
        "AnnualSales": None,
        "AnnualRevenue": None,
        "YearOpened": None,
    }
    if not xml_text or pd.isna(xml_text):
        return result
    try:
        root = ET.fromstring(str(xml_text))
        for elem in root.iter():
            # Quitamos el namespace XML ({http://...}Tag -> Tag)
            tag = elem.tag.split("}")[-1]
            if tag == "BusinessType" and elem.text:
                code = elem.text.strip()
                mapping = {
                    "BM": "Value Added Reseller",
                    "BS": "Specialty Bike Shop",
                    "OS": "Warehouse",
                }
                result["BusinessType"] = mapping.get(code, code)
            elif tag == "NumberEmployees" and elem.text:
                result["NumberEmployees"] = int(elem.text.strip())
            elif tag == "AnnualSales" and elem.text:
                result["AnnualSales"] = float(elem.text.strip())
            elif tag == "AnnualRevenue" and elem.text:
                result["AnnualRevenue"] = float(elem.text.strip())
            elif tag == "YearOpened" and elem.text:
                result["YearOpened"] = int(elem.text.strip())
    except (ET.ParseError, ValueError):
        pass
    return result


def _parse_xml_date(text: str | None):
    """Convierte fechas XML tipo '1966-04-08Z' a datetime.date (o None)."""
    if not text:
        return None
    cleaned = text.strip().rstrip("Zz")
    dt = pd.to_datetime(cleaned, errors="coerce")
    return dt.date() if pd.notna(dt) else None


def _parse_yearly_income(text: str | None) -> float | None:
    """Convierte rangos de ingresos del XML IndividualSurvey a valor numérico MONEY."""
    if not text:
        return None
    cleaned = text.strip().lower()
    bracket_map = {
        "0-25000": 20000.0,
        "25001-50000": 40000.0,
        "50001-75000": 60000.0,
        "75001-100000": 90000.0,
        "greater than 100000": 120000.0,
    }
    if cleaned in bracket_map:
        return bracket_map[cleaned]
    try:
        return float(cleaned.replace(",", ""))
    except ValueError:
        return None


def _parse_person_demographics(xml_text: str | None) -> dict:
    """Extrae atributos demográficos del XML IndividualSurvey en Person.Person."""
    result = {
        "BirthDate": None,
        "MaritalStatus": None,
        "Gender": None,
        "YearlyIncome": None,
        "TotalChildren": None,
        "NumberChildrenAtHome": None,
        "EnglishEducation": None,
        "EnglishOccupation": None,
        "HouseOwnerFlag": None,
        "NumberCarsOwned": None,
        "DateFirstPurchase": None,
        "CommuteDistance": None,
    }
    if not xml_text or pd.isna(xml_text):
        return result
    try:
        root = ET.fromstring(str(xml_text))
        for elem in root.iter():
            tag = elem.tag.split("}")[-1]
            val = elem.text.strip() if elem.text else ""
            if not val:
                continue
            if tag == "BirthDate":
                result["BirthDate"] = _parse_xml_date(val)
            elif tag == "DateFirstPurchase":
                result["DateFirstPurchase"] = _parse_xml_date(val)
            elif tag == "MaritalStatus":
                result["MaritalStatus"] = val[:1]
            elif tag == "Gender":
                result["Gender"] = val[:1]
            elif tag == "YearlyIncome":
                result["YearlyIncome"] = _parse_yearly_income(val)
            elif tag == "TotalChildren":
                result["TotalChildren"] = int(val)
            elif tag == "NumberChildrenAtHome":
                result["NumberChildrenAtHome"] = int(val)
            elif tag == "Education":
                result["EnglishEducation"] = val[:40]
            elif tag == "Occupation":
                result["EnglishOccupation"] = val[:100]
            elif tag == "HomeOwnerFlag":
                result["HouseOwnerFlag"] = val[:1]
            elif tag == "NumberCarsOwned":
                result["NumberCarsOwned"] = int(val)
            elif tag == "CommuteDistance":
                result["CommuteDistance"] = val[:15]
    except (ET.ParseError, ValueError):
        pass
    return result


def _org_depth(org_path: str | None) -> int:
    """Retorna la profundidad jerárquica de un OrganizationPath (ej. '/' -> 0, '/1/2/' -> 2)."""
    if not org_path or pd.isna(org_path):
        return 0
    parts = [p for p in str(org_path).strip().split("/") if p]
    return len(parts)


def _parent_org_path(org_path: str | None) -> str | None:
    """Retorna la ruta del jefe directo a partir de OrganizationPath (ej. '/1/2/' -> '/1/')."""
    if not org_path or pd.isna(org_path):
        return None
    parts = [p for p in str(org_path).strip().split("/") if p]
    if not parts:
        return None
    if len(parts) == 1:
        return "/"
    return "/" + "/".join(parts[:-1]) + "/"


def _build_dim_date(sales_header: pd.DataFrame) -> pd.DataFrame:
    """
    Construye DimDate cubriendo años calendario completos desde la fecha mínima
    hasta la máxima en los pedidos (OrderDate, DueDate, ShipDate).
    Incluye año, semestre, trimestre y mes para los reportes temporales.
    """
    all_dates = pd.concat(
        [
            pd.to_datetime(sales_header["OrderDate"]),
            pd.to_datetime(sales_header["DueDate"]),
            pd.to_datetime(sales_header["ShipDate"]),
        ]
    ).dropna()

    min_year = int(all_dates.min().year)
    max_year = int(all_dates.max().year)
    dates = pd.date_range(start=f"{min_year}-01-01", end=f"{max_year}-12-31", freq="D")

    df = pd.DataFrame({"FullDate": dates})
    df["DateKey"] = (
        df["FullDate"].dt.year * 10000
        + df["FullDate"].dt.month * 100
        + df["FullDate"].dt.day
    ).astype("int64")
    df["FullDateAlternateKey"] = df["FullDate"].dt.date
    # 1=Domingo .. 7=Sábado (estándar SQL Server / AdventureWorksDW)
    df["DayNumberOfWeek"] = ((df["FullDate"].dt.dayofweek + 1) % 7) + 1
    df["EnglishDayNameOfWeek"] = df["FullDate"].dt.dayofweek.map(ENGLISH_DAYS)
    df["SpanishDayNameOfWeek"] = df["FullDate"].dt.dayofweek.map(SPANISH_DAYS)
    df["DayNumberOfMonth"] = df["FullDate"].dt.day
    df["DayNumberOfYear"] = df["FullDate"].dt.dayofyear
    df["WeekNumberOfYear"] = df["FullDate"].dt.isocalendar().week.astype("int64")
    df["MonthNumberOfYear"] = df["FullDate"].dt.month
    df["EnglishMonthName"] = df["MonthNumberOfYear"].map(ENGLISH_MONTHS)
    df["SpanishMonthName"] = df["MonthNumberOfYear"].map(SPANISH_MONTHS)
    df["CalendarQuarter"] = df["FullDate"].dt.quarter
    df["CalendarYear"] = df["FullDate"].dt.year
    df["CalendarSemester"] = np.where(df["MonthNumberOfYear"] <= 6, 1, 2)

    # Año fiscal AdventureWorks inicia el 1 de julio
    df["FiscalYear"] = np.where(
        df["MonthNumberOfYear"] >= 7, df["CalendarYear"] + 1, df["CalendarYear"]
    )
    df["FiscalQuarter"] = ((df["MonthNumberOfYear"] - 7) % 12) // 3 + 1
    df["FiscalSemester"] = np.where(df["MonthNumberOfYear"] >= 7, 1, 2)

    return df[
        [
            "DateKey",
            "FullDateAlternateKey",
            "DayNumberOfWeek",
            "EnglishDayNameOfWeek",
            "SpanishDayNameOfWeek",
            "DayNumberOfMonth",
            "DayNumberOfYear",
            "WeekNumberOfYear",
            "EnglishMonthName",
            "SpanishMonthName",
            "MonthNumberOfYear",
            "CalendarQuarter",
            "CalendarYear",
            "CalendarSemester",
            "FiscalQuarter",
            "FiscalYear",
            "FiscalSemester",
        ]
    ]


def build_shared_dimensions(
    raw_data: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """
    Construye las 8 dimensiones conformadas (compartidas por Internet Sales y Reseller Sales)
    junto con tablas auxiliares de lookup para cruces internos.
    """
    shared: dict[str, pd.DataFrame] = {}
    lookups: dict[str, pd.DataFrame] = {}

    # 1. DimDate
    shared["DimDate"] = _build_dim_date(raw_data["sales_header"])

    # 2. DimCurrency
    currencies = (
        raw_data["currencies"]
        .copy()
        .assign(CurrencyCode=lambda d: d["CurrencyCode"].str.strip())
        .drop_duplicates(subset=["CurrencyCode"])
        .sort_values("CurrencyCode")
        .reset_index(drop=True)
    )
    currencies["CurrencyKey"] = currencies.index + 1
    shared["DimCurrency"] = currencies[
        ["CurrencyKey", "CurrencyCode", "Name"]
    ].rename(
        columns={
            "CurrencyCode": "CurrencyAlternateKey",
            "Name": "CurrencyName",
        }
    )

    # 3. DimPromotion
    promos = raw_data["special_offers"].sort_values("SpecialOfferID").copy()
    shared["DimPromotion"] = pd.DataFrame(
        {
            "PromotionKey": promos["SpecialOfferID"].astype("int64"),
            "PromotionAlternateKey": promos["SpecialOfferID"].astype("int64"),
            "EnglishPromotionName": promos["Description"],
            "DiscountPct": promos["DiscountPct"].astype(float),
            "EnglishPromotionType": promos["Type"],
            "EnglishPromotionCategory": promos["Category"],
            "StartDate": pd.to_datetime(promos["StartDate"]),
            "EndDate": pd.to_datetime(promos["EndDate"]),
            "MinQty": promos["MinQty"].astype("int64"),
            "MaxQty": promos["MaxQty"].astype("Int64"),
        }
    )

    # 4. DimSalesTerritory (incluye fila convencional 'NA' del DW oficial de Microsoft)
    territories = pd.merge(
        raw_data["territories"],
        raw_data["country_regions"].rename(columns={"Name": "CountryName"}),
        on="CountryRegionCode",
        how="left",
    ).sort_values("TerritoryID")
    dim_territory = pd.DataFrame(
        {
            "SalesTerritoryKey": territories["TerritoryID"].astype("int64"),
            "SalesTerritoryAlternateKey": territories["TerritoryID"].astype("int64"),
            "SalesTerritoryRegion": territories["Name"],
            "SalesTerritoryCountry": territories["CountryName"].fillna(
                territories["CountryRegionCode"]
            ),
            "SalesTerritoryGroup": territories["Group"],
        }
    )
    if 0 not in set(dim_territory["SalesTerritoryAlternateKey"]):
        na_key = int(dim_territory["SalesTerritoryKey"].max()) + 1
        na_row = pd.DataFrame(
            [
                {
                    "SalesTerritoryKey": na_key,
                    "SalesTerritoryAlternateKey": 0,
                    "SalesTerritoryRegion": "NA",
                    "SalesTerritoryCountry": "NA",
                    "SalesTerritoryGroup": "NA",
                }
            ]
        )
        dim_territory = pd.concat([dim_territory, na_row], ignore_index=True)
    shared["DimSalesTerritory"] = dim_territory

    # 5. DimProductCategory (Copo de Nieve - Nivel 1)
    categories = raw_data["categories"].sort_values("ProductCategoryID").copy()
    shared["DimProductCategory"] = pd.DataFrame(
        {
            "ProductCategoryKey": categories["ProductCategoryID"].astype("int64"),
            "ProductCategoryAlternateKey": categories["ProductCategoryID"].astype("int64"),
            "EnglishProductCategoryName": categories["Name"],
        }
    )

    # 6. DimProductSubcategory (Copo de Nieve - Nivel 2 -> DimProductCategory)
    subcategories = raw_data["subcategories"].sort_values("ProductSubcategoryID").copy()
    shared["DimProductSubcategory"] = pd.DataFrame(
        {
            "ProductSubcategoryKey": subcategories["ProductSubcategoryID"].astype("int64"),
            "ProductSubcategoryAlternateKey": subcategories["ProductSubcategoryID"].astype("int64"),
            "EnglishProductSubcategoryName": subcategories["Name"],
            "ProductCategoryKey": subcategories["ProductCategoryID"].astype("int64"),
        }
    )

    # 7. DimProduct (Copo de Nieve - Nivel 3 -> DimProductSubcategory | SCD Tipo 2)
    cost_hist = raw_data["product_cost_history"].copy()
    price_hist = raw_data["product_list_price_history"].copy()
    cost_hist["StartDate"] = pd.to_datetime(cost_hist["StartDate"])
    cost_hist["EndDate"] = pd.to_datetime(cost_hist["EndDate"])
    price_hist["StartDate"] = pd.to_datetime(price_hist["StartDate"])
    price_hist["EndDate"] = pd.to_datetime(price_hist["EndDate"])

    prod_hist = pd.merge(
        cost_hist,
        price_hist,
        on=["ProductID", "StartDate"],
        how="outer",
        suffixes=("_cost", "_price"),
    )
    prod_hist["HistEndDate"] = prod_hist["EndDate_cost"].combine_first(
        prod_hist["EndDate_price"]
    )
    prod_hist = prod_hist.rename(
        columns={
            "StartDate": "HistStartDate",
            "StandardCost": "HistStandardCost",
            "ListPrice": "HistListPrice",
        }
    )[
        [
            "ProductID",
            "HistStartDate",
            "HistEndDate",
            "HistStandardCost",
            "HistListPrice",
        ]
    ]

    products = pd.merge(
        raw_data["products"],
        raw_data["product_models"].rename(columns={"Name": "ModelName"}),
        on="ProductModelID",
        how="left",
    ).merge(prod_hist, on="ProductID", how="left")

    has_hist = products["HistStartDate"].notna()
    products["FinalStartDate"] = pd.to_datetime(
        products["HistStartDate"].where(
            has_hist, pd.to_datetime(products["SellStartDate"])
        )
    )
    products["FinalEndDate"] = pd.to_datetime(
        products["HistEndDate"].where(
            has_hist, pd.to_datetime(products["SellEndDate"])
        )
    )
    products["FinalStandardCost"] = (
        products["HistStandardCost"]
        .combine_first(products["StandardCost"])
        .astype(float)
    )
    products["FinalListPrice"] = (
        products["HistListPrice"].combine_first(products["ListPrice"]).astype(float)
    )

    products = products.sort_values(["ProductID", "FinalStartDate"]).reset_index(
        drop=True
    )
    products["ProductKey"] = (products.index + 1).astype("int64")

    shared["DimProduct"] = pd.DataFrame(
        {
            "ProductKey": products["ProductKey"],
            "ProductAlternateKey": products["ProductNumber"],
            "ProductSubcategoryKey": products["ProductSubcategoryID"].astype("Int64"),
            "EnglishProductName": products["Name"],
            "StandardCost": products["FinalStandardCost"],
            "FinishedGoodsFlag": products["FinishedGoodsFlag"].astype(bool),
            "Color": products["Color"],
            "SafetyStockLevel": products["SafetyStockLevel"].astype("Int64"),
            "ReorderPoint": products["ReorderPoint"].astype("Int64"),
            "ListPrice": products["FinalListPrice"],
            "Size": products["Size"],
            "Weight": products["Weight"].astype(float),
            "DaysToManufacture": products["DaysToManufacture"].astype("Int64"),
            "ProductLine": products["ProductLine"].str.strip(),
            "Class": products["Class"].str.strip(),
            "Style": products["Style"].str.strip(),
            "ModelName": products["ModelName"],
            "StartDate": products["FinalStartDate"],
            "EndDate": products["FinalEndDate"],
            "Status": np.where(products["FinalEndDate"].isna(), "Current", None),
        }
    )

    # Lookup SCD Tipo 2 para cruce temporal (Point-in-Time) de productos en hechos
    lookups["product_scd2"] = products[
        [
            "ProductID",
            "ProductKey",
            "FinalStandardCost",
            "FinalStartDate",
            "FinalEndDate",
        ]
    ].rename(
        columns={
            "FinalStandardCost": "StandardCost",
            "FinalStartDate": "SCD_StartDate",
            "FinalEndDate": "SCD_EndDate",
        }
    )

    # 8. DimGeography (Copo de Nieve -> DimSalesTerritory)
    # Filtramos únicamente direcciones asociadas a clientes B2C y tiendas B2B
    # (evita incluir direcciones exclusivas de proveedores/empleados como hace el DW oficial)
    valid_entities = set(raw_data["customers"]["PersonID"].dropna().astype("int64")) | set(
        raw_data["customers"]["StoreID"].dropna().astype("int64")
    )
    valid_addr_ids = set(
        raw_data["business_entity_addresses"][
            raw_data["business_entity_addresses"]["BusinessEntityID"].isin(valid_entities)
        ]["AddressID"].dropna().astype("int64")
    )
    if "BillToAddressID" in raw_data["sales_header"].columns:
        valid_addr_ids |= set(
            raw_data["sales_header"]["BillToAddressID"].dropna().astype("int64")
        )

    addresses_filtered = raw_data["addresses"][
        raw_data["addresses"]["AddressID"].isin(valid_addr_ids)
    ].copy()

    addr_full = (
        addresses_filtered.merge(
            raw_data["state_provinces"].rename(columns={"Name": "StateProvinceName"}),
            on="StateProvinceID",
            how="left",
        )
        .merge(
            raw_data["country_regions"].rename(
                columns={"Name": "EnglishCountryRegionName"}
            ),
            on="CountryRegionCode",
            how="left",
        )
    )
    addr_full["City"] = addr_full["City"].str.strip().str.slice(0, 30)
    addr_full["StateProvinceCode"] = (
        addr_full["StateProvinceCode"].str.strip().str.slice(0, 3)
    )
    addr_full["CountryRegionCode"] = (
        addr_full["CountryRegionCode"].str.strip().str.slice(0, 3)
    )
    addr_full["PostalCode"] = addr_full["PostalCode"].str.strip().str.slice(0, 15)

    geo_cols = [
        "City",
        "StateProvinceCode",
        "StateProvinceName",
        "CountryRegionCode",
        "EnglishCountryRegionName",
        "PostalCode",
        "TerritoryID",
    ]
    dim_geo = (
        addr_full[geo_cols]
        .drop_duplicates()
        .sort_values(
            ["EnglishCountryRegionName", "StateProvinceName", "City", "PostalCode"],
            na_position="last",
        )
        .reset_index(drop=True)
    )
    dim_geo["GeographyKey"] = dim_geo.index + 1
    dim_geo = dim_geo.rename(columns={"TerritoryID": "SalesTerritoryKey"})
    dim_geo["SalesTerritoryKey"] = dim_geo["SalesTerritoryKey"].astype("Int64")

    shared["DimGeography"] = dim_geo[
        [
            "GeographyKey",
            "City",
            "StateProvinceCode",
            "StateProvinceName",
            "CountryRegionCode",
            "EnglishCountryRegionName",
            "PostalCode",
            "SalesTerritoryKey",
        ]
    ]

    # Lookup auxiliar: AddressID -> (GeographyKey, AddressLine1)
    lookups["address_to_geo"] = pd.merge(
        addr_full[["AddressID", "AddressLine1"] + geo_cols].rename(
            columns={"TerritoryID": "SalesTerritoryKey"}
        ),
        shared["DimGeography"],
        on=[
            "City",
            "StateProvinceCode",
            "StateProvinceName",
            "CountryRegionCode",
            "EnglishCountryRegionName",
            "PostalCode",
            "SalesTerritoryKey",
        ],
        how="left",
    )[["AddressID", "GeographyKey", "AddressLine1"]].drop_duplicates(
        subset=["AddressID"]
    )

    print("[TRANSFORM] 8 dimensiones compartidas construidas.")
    return shared, lookups


def _resolve_scd2_lookup(
    fact_df: pd.DataFrame,
    scd_lookup: pd.DataFrame,
    left_id: str,
    right_id: str,
    value_cols: list[str],
) -> pd.DataFrame:
    """
    Realiza el cruce temporal (Point-in-Time Lookup) para dimensiones SCD Tipo 2:
    busca la versión cuya vigencia [SCD_StartDate, SCD_EndDate] contiene OrderDate.
    Si una venta ocurre fuera del rango histórico registrado (ej. liquidación de
    inventario 1 día después de SellEndDate), asigna la versión histórica más cercana
    para no perder transacciones reales del OLTP.
    """
    base_keys = fact_df[
        ["SalesOrderID", "SalesOrderDetailID", left_id, "OrderDate"]
    ].copy()
    candidates = pd.merge(
        base_keys,
        scd_lookup[[right_id, "SCD_StartDate", "SCD_EndDate"] + value_cols],
        left_on=left_id,
        right_on=right_id,
        how="inner",
    )
    order_dt = pd.to_datetime(candidates["OrderDate"])
    in_range = (order_dt >= candidates["SCD_StartDate"]) & (
        candidates["SCD_EndDate"].isna() | (order_dt <= candidates["SCD_EndDate"])
    )
    started_before = order_dt >= candidates["SCD_StartDate"]

    candidates["_tier"] = np.where(in_range, 0, np.where(started_before, 1, 2))
    candidates["_dist"] = (order_dt - candidates["SCD_StartDate"]).abs()

    best = (
        candidates.sort_values(
            ["SalesOrderID", "SalesOrderDetailID", "_tier", "_dist"]
        )
        .drop_duplicates(subset=["SalesOrderID", "SalesOrderDetailID"])[
            ["SalesOrderID", "SalesOrderDetailID"] + value_cols
        ]
    )
    return pd.merge(
        fact_df,
        best,
        on=["SalesOrderID", "SalesOrderDetailID"],
        how="inner",
        validate="one_to_one",
    )


def _prepare_fact_measures(
    orders: pd.DataFrame,
    shared_dims: dict[str, pd.DataFrame],
    lookups: dict[str, pd.DataFrame],
    currency_rates: pd.DataFrame,
) -> pd.DataFrame:
    """
    Aplica los lookups de dimensiones compartidas (incluyendo cruce temporal SCD2
    para DimProduct) y calcula las 10 medidas de negocio manteniendo la granularidad
    (SalesOrderNumber + SalesOrderLineNumber).
    """
    df = orders.sort_values(["SalesOrderID", "SalesOrderDetailID"]).copy()

    # Número de línea consecutivo dentro de cada orden (1, 2, 3...)
    df["SalesOrderLineNumber"] = df.groupby("SalesOrderID").cumcount() + 1

    # Llaves de fecha (YYYYMMDD)
    df["OrderDateKey"] = _to_date_key(df["OrderDate"])
    df["DueDateKey"] = _to_date_key(df["DueDate"])
    df["ShipDateKey"] = _to_date_key(df["ShipDate"])

    # Lookup SCD Tipo 2 de DimProduct vigente en OrderDate (ProductKey + StandardCost histórico)
    df = _resolve_scd2_lookup(
        df,
        lookups["product_scd2"],
        left_id="ProductID",
        right_id="ProductID",
        value_cols=["ProductKey", "StandardCost"],
    )

    # Lookup de DimPromotion
    df = pd.merge(
        df,
        shared_dims["DimPromotion"][["PromotionKey", "PromotionAlternateKey"]],
        left_on="SpecialOfferID",
        right_on="PromotionAlternateKey",
        how="inner",
    )

    # Lookup de DimSalesTerritory
    df = pd.merge(
        df,
        shared_dims["DimSalesTerritory"][
            ["SalesTerritoryKey", "SalesTerritoryAlternateKey"]
        ],
        left_on="TerritoryID",
        right_on="SalesTerritoryAlternateKey",
        how="inner",
    )

    # Lookup de DimCurrency (si CurrencyRateID es NULL, la venta fue en USD)
    df = pd.merge(
        df,
        currency_rates[["CurrencyRateID", "ToCurrencyCode"]],
        on="CurrencyRateID",
        how="left",
    )
    df["ToCurrencyCode"] = df["ToCurrencyCode"].str.strip().fillna("USD")
    df = pd.merge(
        df,
        shared_dims["DimCurrency"][["CurrencyKey", "CurrencyAlternateKey"]],
        left_on="ToCurrencyCode",
        right_on="CurrencyAlternateKey",
        how="inner",
    )

    # Cálculo de las 10 medidas de negocio
    df["OrderQuantity"] = df["OrderQty"].astype("int64")
    df["UnitPrice"] = df["UnitPrice"].astype(float)
    df["ExtendedAmount"] = df["OrderQuantity"] * df["UnitPrice"]
    df["UnitPriceDiscountPct"] = df["UnitPriceDiscount"].astype(float)
    df["DiscountAmount"] = df["ExtendedAmount"] * df["UnitPriceDiscountPct"]
    df["ProductStandardCost"] = df["StandardCost"].fillna(0.0).astype(float)
    df["TotalProductCost"] = df["OrderQuantity"] * df["ProductStandardCost"]
    df["SalesAmount"] = df["LineTotal"].astype(float)

    # Prorrateo proporcional de impuestos y flete desde el encabezado hacia cada línea
    subtotal = df["SubTotal"].astype(float)
    line_share = np.where(subtotal != 0, df["SalesAmount"] / subtotal, 0.0)
    df["TaxAmt"] = df["TaxAmt"].astype(float) * line_share
    df["Freight"] = df["Freight"].astype(float) * line_share

    return df


def build_internet_sales_datamart(
    raw_data: dict[str, pd.DataFrame],
    shared_dims: dict[str, pd.DataFrame],
    lookups: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """
    Construye el Datamart 1: Ventas por Internet (OnlineOrderFlag = 1).
    Genera DimCustomer y FactInternetSales.
    """
    internet_headers = raw_data["sales_header"][
        raw_data["sales_header"]["OnlineOrderFlag"] == True  # noqa: E712
    ].copy()

    # 1. DimCustomer (clientes individuales de ventas por internet)
    internet_customer_ids = set(internet_headers["CustomerID"].unique())
    cust = raw_data["customers"][
        (
            raw_data["customers"]["PersonID"].notna()
            & raw_data["customers"]["StoreID"].isna()
        )
        | raw_data["customers"]["CustomerID"].isin(internet_customer_ids)
    ].copy()

    # Email principal por persona
    emails = raw_data["email_addresses"].drop_duplicates(subset=["BusinessEntityID"])

    # Dirección principal por persona (prioriza Home: AddressTypeID == 2)
    bea = raw_data["business_entity_addresses"].copy()
    bea["priority"] = np.where(bea["AddressTypeID"] == 2, 0, 1)
    bea_primary = (
        bea.sort_values(["BusinessEntityID", "priority", "AddressID"])
        .drop_duplicates(subset=["BusinessEntityID"])[["BusinessEntityID", "AddressID"]]
    )

    # Respaldo de dirección desde BillToAddressID del pedido si faltara en BusinessEntityAddress
    order_bill_addr = (
        internet_headers[["CustomerID", "BillToAddressID"]]
        .dropna()
        .drop_duplicates(subset=["CustomerID"])
    )

    cust = (
        cust.merge(
            raw_data["persons"],
            left_on="PersonID",
            right_on="BusinessEntityID",
            how="left",
        )
        .merge(emails, left_on="PersonID", right_on="BusinessEntityID", how="left", suffixes=("", "_email"))
        .merge(bea_primary, left_on="PersonID", right_on="BusinessEntityID", how="left", suffixes=("", "_addr"))
        .merge(order_bill_addr, on="CustomerID", how="left")
    )
    cust["FinalAddressID"] = cust["AddressID"].fillna(cust["BillToAddressID"])
    cust = cust.merge(
        lookups["address_to_geo"],
        left_on="FinalAddressID",
        right_on="AddressID",
        how="left",
        suffixes=("", "_geo"),
    )

    # Parseo de Demographics XML de Person.Person (perfil demográfico B2C)
    person_demo_df = pd.DataFrame(
        [_parse_person_demographics(x) for x in cust["Demographics"]],
        index=cust.index,
    )
    cust = pd.concat([cust, person_demo_df], axis=1)

    dim_customer = pd.DataFrame(
        {
            "CustomerKey": cust["CustomerID"].astype("int64"),
            "GeographyKey": cust["GeographyKey"].astype("Int64"),
            "CustomerAlternateKey": cust["AccountNumber"],
            "Title": cust["Title"],
            "FirstName": cust["FirstName"],
            "MiddleName": cust["MiddleName"],
            "LastName": cust["LastName"],
            "BirthDate": cust["BirthDate"],
            "MaritalStatus": cust["MaritalStatus"],
            "Gender": cust["Gender"],
            "EmailAddress": cust["EmailAddress"],
            "YearlyIncome": cust["YearlyIncome"].astype(float),
            "TotalChildren": cust["TotalChildren"].astype("Int64"),
            "NumberChildrenAtHome": cust["NumberChildrenAtHome"].astype("Int64"),
            "EnglishEducation": cust["EnglishEducation"],
            "EnglishOccupation": cust["EnglishOccupation"],
            "HouseOwnerFlag": cust["HouseOwnerFlag"],
            "NumberCarsOwned": cust["NumberCarsOwned"].astype("Int64"),
            "AddressLine1": cust["AddressLine1"],
            "DateFirstPurchase": cust["DateFirstPurchase"],
            "CommuteDistance": cust["CommuteDistance"],
        }
    ).drop_duplicates(subset=["CustomerKey"])

    # 2. FactInternetSales
    internet_orders = pd.merge(
        internet_headers,
        raw_data["sales_detail"],
        on="SalesOrderID",
        how="inner",
        validate="one_to_many",
    )
    fact_df = _prepare_fact_measures(
        internet_orders, shared_dims, lookups, raw_data["currency_rates"]
    )
    fact_df = pd.merge(
        fact_df,
        dim_customer[["CustomerKey"]],
        left_on="CustomerID",
        right_on="CustomerKey",
        how="inner",
    )

    fact_internet = fact_df[
        [
            "ProductKey",
            "OrderDateKey",
            "DueDateKey",
            "ShipDateKey",
            "CustomerKey",
            "PromotionKey",
            "CurrencyKey",
            "SalesTerritoryKey",
            "SalesOrderNumber",
            "SalesOrderLineNumber",
            "RevisionNumber",
            "OrderQuantity",
            "UnitPrice",
            "ExtendedAmount",
            "UnitPriceDiscountPct",
            "DiscountAmount",
            "ProductStandardCost",
            "TotalProductCost",
            "SalesAmount",
            "TaxAmt",
            "Freight",
        ]
    ]

    print(
        f"[TRANSFORM] Datamart Internet Sales listo: "
        f"DimCustomer ({len(dim_customer)} filas), FactInternetSales ({len(fact_internet)} filas)."
    )
    return {
        "DimCustomer": dim_customer,
        "FactInternetSales": fact_internet,
    }


def build_reseller_sales_datamart(
    raw_data: dict[str, pd.DataFrame],
    shared_dims: dict[str, pd.DataFrame],
    lookups: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """
    Construye el Datamart 2: Ventas por Revendedores / Sucursales (OnlineOrderFlag = 0).
    Genera DimReseller, DimEmployee y FactResellerSales.
    """
    reseller_headers = raw_data["sales_header"][
        raw_data["sales_header"]["OnlineOrderFlag"] == False  # noqa: E712
    ].copy()

    # 1. DimReseller (1 fila por sucursal/tienda en Sales.Store)
    stores = raw_data["stores"].sort_values("BusinessEntityID").copy()

    # AccountNumber de referencia desde Sales.Customer para cada StoreID
    store_accounts = (
        raw_data["customers"][raw_data["customers"]["StoreID"].notna()][
            ["StoreID", "AccountNumber"]
        ]
        .sort_values(["StoreID", "AccountNumber"])
        .drop_duplicates(subset=["StoreID"])
    )

    # Dirección principal de cada tienda (prioriza Main Office: AddressTypeID == 3)
    bea = raw_data["business_entity_addresses"].copy()
    bea["priority"] = np.where(bea["AddressTypeID"] == 3, 0, 1)
    store_addr = (
        bea.sort_values(["BusinessEntityID", "priority", "AddressID"])
        .drop_duplicates(subset=["BusinessEntityID"])[["BusinessEntityID", "AddressID"]]
    )

    # Parseo de Demographics XML (BusinessType, AnnualSales, AnnualRevenue, YearOpened)
    demo_df = pd.DataFrame(
        [_parse_store_demographics(x) for x in stores["Demographics"]],
        index=stores.index,
    )
    stores = pd.concat([stores, demo_df], axis=1)

    # Primer y último año de orden por tienda revendedora
    reseller_order_years = (
        reseller_headers[["CustomerID", "OrderDate"]]
        .merge(
            raw_data["customers"][["CustomerID", "StoreID"]].dropna(),
            on="CustomerID",
            how="inner",
        )
        .assign(_OrderYear=lambda d: pd.to_datetime(d["OrderDate"]).dt.year)
        .groupby("StoreID", as_index=False)["_OrderYear"]
        .agg(FirstOrderYear="min", LastOrderYear="max")
    )

    stores = (
        stores.merge(
            store_accounts,
            left_on="BusinessEntityID",
            right_on="StoreID",
            how="left",
        )
        .merge(
            reseller_order_years,
            left_on="BusinessEntityID",
            right_on="StoreID",
            how="left",
            suffixes=("", "_ord"),
        )
        .merge(store_addr, on="BusinessEntityID", how="left")
        .merge(lookups["address_to_geo"], on="AddressID", how="left")
    )

    fallback_alt = stores["BusinessEntityID"].apply(lambda x: f"AW{int(x):08d}")
    dim_reseller = pd.DataFrame(
        {
            "ResellerKey": stores["BusinessEntityID"].astype("int64"),
            "GeographyKey": stores["GeographyKey"].astype("Int64"),
            "ResellerAlternateKey": stores["AccountNumber"].fillna(fallback_alt),
            "ResellerName": stores["Name"],
            "BusinessType": stores["BusinessType"],
            "NumberEmployees": stores["NumberEmployees"].astype("Int64"),
            "FirstOrderYear": stores["FirstOrderYear"].astype("Int64"),
            "LastOrderYear": stores["LastOrderYear"].astype("Int64"),
            "AddressLine1": stores["AddressLine1"],
            "AnnualSales": stores["AnnualSales"].astype(float),
            "AnnualRevenue": stores["AnnualRevenue"].astype(float),
            "YearOpened": stores["YearOpened"].astype("Int64"),
        }
    ).drop_duplicates(subset=["ResellerKey"])

    # 2. DimEmployee (empleados y vendedores con historial SCD Tipo 2 + jerarquía ParentEmployeeKey)
    emails = raw_data["email_addresses"].drop_duplicates(subset=["BusinessEntityID"])
    sales_persons = raw_data["sales_persons"].copy()
    sales_persons["SalesPersonFlag"] = True

    edh = (
        raw_data["employee_dept_history"]
        .merge(raw_data["departments"], on="DepartmentID", how="left")
        .copy()
    )
    edh["StartDate"] = pd.to_datetime(edh["StartDate"])
    edh["EndDate"] = pd.to_datetime(edh["EndDate"])

    emp = (
        edh.merge(raw_data["employees"], on="BusinessEntityID", how="inner")
        .merge(raw_data["persons"], on="BusinessEntityID", how="inner")
        .merge(emails, on="BusinessEntityID", how="left")
        .merge(sales_persons, on="BusinessEntityID", how="left")
    )
    # Orden topológico por profundidad organizacional para que el jefe siempre tenga
    # EmployeeKey menor que sus subordinados y la FK recursiva se inserte sin errores
    emp["_org_depth"] = emp["OrganizationPath"].apply(_org_depth)
    emp["_parent_path"] = emp["OrganizationPath"].apply(_parent_org_path)
    emp = emp.sort_values(
        ["_org_depth", "BusinessEntityID", "StartDate"]
    ).reset_index(drop=True)
    emp["EmployeeKey"] = (emp.index + 1).astype("int64")

    # Mapa OrganizationPath -> EmployeeKey vigente del jefe directo
    emp_for_parent = emp.assign(_is_current=emp["EndDate"].isna().astype(int))
    parent_key_map = (
        emp_for_parent.sort_values(
            ["OrganizationPath", "_is_current", "StartDate"],
            ascending=[True, False, False],
        )
        .drop_duplicates(subset=["OrganizationPath"])
        .set_index("OrganizationPath")["EmployeeKey"]
        .to_dict()
    )
    emp["ParentEmployeeKey"] = emp["_parent_path"].map(parent_key_map).astype("Int64")

    end_dates_obj = emp["EndDate"].dt.date.astype(object).where(
        emp["EndDate"].notna(), None
    )
    dim_employee = pd.DataFrame(
        {
            "EmployeeKey": emp["EmployeeKey"],
            "ParentEmployeeKey": emp["ParentEmployeeKey"],
            "SalesTerritoryKey": emp["TerritoryID"].astype("Int64"),
            "EmployeeNationalIDAlternateKey": emp["NationalIDNumber"],
            "FirstName": emp["FirstName"],
            "MiddleName": emp["MiddleName"],
            "LastName": emp["LastName"],
            "Title": emp["JobTitle"],
            "DepartmentName": emp["DepartmentName"],
            "HireDate": pd.to_datetime(emp["HireDate"]).dt.date,
            "BirthDate": pd.to_datetime(emp["BirthDate"]).dt.date,
            "EmailAddress": emp["EmailAddress"],
            "MaritalStatus": emp["MaritalStatus"].str.strip(),
            "Gender": emp["Gender"].str.strip(),
            "SalariedFlag": emp["SalariedFlag"].astype(bool),
            "CurrentFlag": emp["CurrentFlag"].astype(bool),
            "SalesPersonFlag": emp["SalesPersonFlag"].fillna(False).astype(bool),
            "StartDate": emp["StartDate"].dt.date,
            "EndDate": end_dates_obj,
            "Status": np.where(emp["EndDate"].isna(), "Current", None),
        }
    )

    emp_scd2 = emp[
        ["BusinessEntityID", "EmployeeKey", "StartDate", "EndDate"]
    ].rename(columns={"StartDate": "SCD_StartDate", "EndDate": "SCD_EndDate"})

    # 3. FactResellerSales
    reseller_orders = pd.merge(
        reseller_headers,
        raw_data["sales_detail"],
        on="SalesOrderID",
        how="inner",
        validate="one_to_many",
    )
    fact_df = _prepare_fact_measures(
        reseller_orders, shared_dims, lookups, raw_data["currency_rates"]
    )

    # Cruce CustomerID -> StoreID -> ResellerKey
    customer_store = raw_data["customers"][["CustomerID", "StoreID"]].dropna()
    fact_df = pd.merge(fact_df, customer_store, on="CustomerID", how="inner")
    fact_df = pd.merge(
        fact_df,
        dim_reseller[["ResellerKey"]],
        left_on="StoreID",
        right_on="ResellerKey",
        how="inner",
    )
    # Cruce temporal SCD Tipo 2: SalesPersonID + OrderDate -> EmployeeKey vigente
    fact_df = _resolve_scd2_lookup(
        fact_df,
        emp_scd2,
        left_id="SalesPersonID",
        right_id="BusinessEntityID",
        value_cols=["EmployeeKey"],
    )

    fact_reseller = fact_df[
        [
            "ProductKey",
            "OrderDateKey",
            "DueDateKey",
            "ShipDateKey",
            "ResellerKey",
            "EmployeeKey",
            "PromotionKey",
            "CurrencyKey",
            "SalesTerritoryKey",
            "SalesOrderNumber",
            "SalesOrderLineNumber",
            "RevisionNumber",
            "OrderQuantity",
            "UnitPrice",
            "ExtendedAmount",
            "UnitPriceDiscountPct",
            "DiscountAmount",
            "ProductStandardCost",
            "TotalProductCost",
            "SalesAmount",
            "TaxAmt",
            "Freight",
        ]
    ]

    print(
        f"[TRANSFORM] Datamart Reseller Sales listo: "
        f"DimReseller ({len(dim_reseller)} filas), DimEmployee ({len(dim_employee)} filas), "
        f"FactResellerSales ({len(fact_reseller)} filas)."
    )
    return {
        "DimReseller": dim_reseller,
        "DimEmployee": dim_employee,
        "FactResellerSales": fact_reseller,
    }


def transform_data(
    raw_data: dict[str, pd.DataFrame], datamart: str = "all"
) -> dict[str, pd.DataFrame]:
    """
    Orquesta la transformación del modelo dimensional Copo de Nieve según el datamart
    seleccionado: 'all' (ambos), 'internet' (Internet Sales) o 'reseller' (Reseller Sales).
    """
    if datamart not in ("all", "internet", "reseller"):
        raise ValueError(f"Datamart inválido: {datamart}. Usa 'all', 'internet' o 'reseller'.")

    shared_dims, lookups = build_shared_dimensions(raw_data)
    transformed: dict[str, pd.DataFrame] = dict(shared_dims)

    if datamart in ("all", "internet"):
        transformed.update(build_internet_sales_datamart(raw_data, shared_dims, lookups))

    if datamart in ("all", "reseller"):
        transformed.update(build_reseller_sales_datamart(raw_data, shared_dims, lookups))

    print(f"[TRANSFORM] Transformación completada para datamart='{datamart}'.")
    return transformed
