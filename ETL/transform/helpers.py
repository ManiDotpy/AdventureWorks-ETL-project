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
