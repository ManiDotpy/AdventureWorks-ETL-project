import numpy as np
import pandas as pd

from ETL.transform.helpers import (
    _org_depth,
    _parent_org_path,
    _parse_store_demographics,
    _prepare_fact_measures,
    _resolve_scd2_lookup,
)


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

    # Parseo de Demographics XML (BusinessType, NumberEmployees, AnnualSales, AnnualRevenue, YearOpened)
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
