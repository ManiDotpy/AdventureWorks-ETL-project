import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


# Dimensiones compartidas (conformadas) en orden jerárquico de llaves foráneas
SHARED_DIMENSIONS: list[tuple[str, str]] = [
    ("DimDate", "DateKey"),
    ("DimCurrency", "CurrencyKey"),
    ("DimPromotion", "PromotionKey"),
    ("DimSalesTerritory", "SalesTerritoryKey"),
    ("DimProductCategory", "ProductCategoryKey"),
    ("DimProductSubcategory", "ProductSubcategoryKey"),
    ("DimProduct", "ProductKey"),
    ("DimGeography", "GeographyKey"),
]

# Orden estricto de inserción para respetar todas las restricciones PK / FK en SQL Server:
# 1. Dimensiones independientes -> 2. Jerarquías Copo de Nieve -> 3. Tablas de hechos
LOAD_ORDER: list[str] = [
    "DimDate",
    "DimCurrency",
    "DimPromotion",
    "DimSalesTerritory",
    "DimProductCategory",
    "DimProductSubcategory",
    "DimProduct",
    "DimGeography",
    "DimCustomer",
    "DimReseller",
    "DimEmployee",
    "FactInternetSales",
    "FactResellerSales",
]


def _prepare_df_for_sqlserver(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convierte tipos nulos de Pandas (pd.NA, NaT, NaN) en valores Python None
    compatibles con pyodbc + fast_executemany en SQL Server.
    """
    clean = df.copy()
    for col in clean.columns:
        dtype = clean[col].dtype
        if pd.api.types.is_extension_array_dtype(dtype) and pd.api.types.is_integer_dtype(dtype):
            clean[col] = clean[col].astype(object).where(clean[col].notna(), None)
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            clean[col] = clean[col].astype(object).where(clean[col].notna(), None)
        elif pd.api.types.is_float_dtype(dtype):
            clean[col] = clean[col].astype(object).where(clean[col].notna(), None)
        elif pd.api.types.is_string_dtype(dtype) or dtype == object:
            clean[col] = clean[col].astype(object).where(clean[col].notna(), None)
    return clean


def _insert_dataframe(conn, table_name: str, df: pd.DataFrame) -> None:
    """Inserta un DataFrame usando if_exists='append' respetando PK/FK existentes."""
    if df.empty:
        print(f"[LOAD] {table_name}: 0 filas nuevas para insertar.")
        return

    prepared = _prepare_df_for_sqlserver(df)
    prepared.to_sql(
        name=table_name,
        con=conn,
        schema="dbo",
        if_exists="append",
        index=False,
        chunksize=1000,
    )
    print(f"[LOAD] {table_name}: {len(prepared)} filas cargadas.")


def _load_shared_dimensions_incremental(
    conn, transformed_data: dict[str, pd.DataFrame]
) -> None:
    """
    Inserta únicamente las filas faltantes en las dimensiones compartidas.
    Permite ejecutar --datamart internet o --datamart reseller por separado
    sin borrar ni afectar las llaves foráneas del otro datamart ya cargado.
    """
    for table_name, pk_col in SHARED_DIMENSIONS:
        if table_name not in transformed_data:
            continue
        existing = pd.read_sql(text(f"SELECT {pk_col} FROM dbo.{table_name}"), conn)
        existing_keys = set(existing[pk_col].tolist())
        df = transformed_data[table_name]
        new_rows = df[~df[pk_col].isin(existing_keys)]
        if len(new_rows) == 0:
            print(
                f"[LOAD] {table_name}: ya contiene todas las llaves "
                f"({len(existing_keys)} filas existentes)."
            )
        else:
            _insert_dataframe(conn, table_name, new_rows)


def load_datamarts(
    dw_engine: Engine,
    transformed_data: dict[str, pd.DataFrame],
    datamart: str = "all",
) -> None:
    """
    Inserta las dimensiones y tablas de hechos transformadas en la base de datos
    SQL Server destino respetando el orden estricto de integridad referencial
    y conservando las restricciones PK / FK creadas por el script DDL.

    Parámetros:
        dw_engine (Engine): Conexión activa de SQLAlchemy hacia AdventureWorks_Datamarts.
        transformed_data (dict[str, pd.DataFrame]): Tablas transformadas desde transform.py.
        datamart (str): 'all' (recarga completa), 'internet' o 'reseller'.
    """
    if datamart not in ("all", "internet", "reseller"):
        raise ValueError(f"Datamart inválido: {datamart}. Usa 'all', 'internet' o 'reseller'.")

    with dw_engine.begin() as conn:
        if datamart == "all":
            # Limpieza controlada en orden inverso de FKs (preserva tablas, PKs y FKs)
            for table_name in reversed(LOAD_ORDER):
                conn.execute(text(f"DELETE FROM dbo.{table_name}"))
            print("[LOAD] Limpieza previa de las 13 tablas completada (modo 'all').")

            # Carga completa en orden estricto de dependencias
            for table_name in LOAD_ORDER:
                if table_name in transformed_data:
                    _insert_dataframe(conn, table_name, transformed_data[table_name])

        elif datamart == "internet":
            # Limpia solo el datamart de Internet sin tocar Reseller Sales
            conn.execute(text("DELETE FROM dbo.FactInternetSales"))
            conn.execute(text("DELETE FROM dbo.DimCustomer"))
            print("[LOAD] Limpieza previa de Internet Sales completada.")

            _load_shared_dimensions_incremental(conn, transformed_data)
            _insert_dataframe(conn, "DimCustomer", transformed_data["DimCustomer"])
            _insert_dataframe(
                conn, "FactInternetSales", transformed_data["FactInternetSales"]
            )

        elif datamart == "reseller":
            # Limpia solo el datamart de Reseller sin tocar Internet Sales
            conn.execute(text("DELETE FROM dbo.FactResellerSales"))
            conn.execute(text("DELETE FROM dbo.DimReseller"))
            conn.execute(text("DELETE FROM dbo.DimEmployee"))
            print("[LOAD] Limpieza previa de Reseller Sales completada.")

            _load_shared_dimensions_incremental(conn, transformed_data)
            _insert_dataframe(conn, "DimReseller", transformed_data["DimReseller"])
            _insert_dataframe(conn, "DimEmployee", transformed_data["DimEmployee"])
            _insert_dataframe(
                conn, "FactResellerSales", transformed_data["FactResellerSales"]
            )
