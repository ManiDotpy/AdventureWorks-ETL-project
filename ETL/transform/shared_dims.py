import numpy as np
import pandas as pd

from ETL.transform.helpers import (
    ENGLISH_DAYS,
    ENGLISH_MONTHS,
    SPANISH_DAYS,
    SPANISH_MONTHS,
)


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
