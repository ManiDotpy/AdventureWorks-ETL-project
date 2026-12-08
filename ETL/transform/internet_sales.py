import numpy as np
import pandas as pd

from ETL.transform.helpers import (
    _parse_person_demographics,
    _prepare_fact_measures,
)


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
