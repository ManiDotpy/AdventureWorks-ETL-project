import warnings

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

# Llaves primarias de cada tabla del DW para operaciones de upsert (MERGE)
TABLE_PRIMARY_KEYS: dict[str, list[str]] = {
    "DimDate": ["DateKey"],
    "DimCurrency": ["CurrencyKey"],
    "DimPromotion": ["PromotionKey"],
    "DimSalesTerritory": ["SalesTerritoryKey"],
    "DimProductCategory": ["ProductCategoryKey"],
    "DimProductSubcategory": ["ProductSubcategoryKey"],
    "DimProduct": ["ProductKey"],
    "DimGeography": ["GeographyKey"],
    "DimCustomer": ["CustomerKey"],
    "DimReseller": ["ResellerKey"],
    "DimEmployee": ["EmployeeKey"],
    "FactInternetSales": ["SalesOrderNumber", "SalesOrderLineNumber"],
    "FactResellerSales": ["SalesOrderNumber", "SalesOrderLineNumber"],
}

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

INTERNET_TABLES: list[str] = [
    "DimDate",
    "DimCurrency",
    "DimPromotion",
    "DimSalesTerritory",
    "DimProductCategory",
    "DimProductSubcategory",
    "DimProduct",
    "DimGeography",
    "DimCustomer",
    "FactInternetSales",
]

RESELLER_TABLES: list[str] = [
    "DimDate",
    "DimCurrency",
    "DimPromotion",
    "DimSalesTerritory",
    "DimProductCategory",
    "DimProductSubcategory",
    "DimProduct",
    "DimGeography",
    "DimReseller",
    "DimEmployee",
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


def _get_table_column_types(conn, table_name: str) -> dict[str, str]:
    """Obtiene los tipos de datos exactos de SQL Server para cada columna de una tabla."""
    rows = conn.execute(
        text(
            "SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, "
            "NUMERIC_PRECISION, NUMERIC_SCALE "
            "FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = :table_name"
        ),
        {"table_name": table_name},
    ).fetchall()

    col_types: dict[str, str] = {}
    for col_name, data_type, char_len, num_prec, num_scale in rows:
        dt = data_type.upper()
        if dt in ("NVARCHAR", "VARCHAR", "NCHAR", "CHAR"):
            length = "MAX" if char_len == -1 else str(char_len)
            col_types[col_name] = f"{dt}({length})"
        elif dt in ("DECIMAL", "NUMERIC"):
            col_types[col_name] = f"{dt}({num_prec}, {num_scale})"
        else:
            col_types[col_name] = dt
    return col_types


def _upsert_dataframe(conn, table_name: str, df: pd.DataFrame) -> None:
    """
    Inserta filas nuevas y actualiza las existentes en SQL Server mediante
    una tabla temporal de staging y MERGE, sin borrar los datos previos del DW.
    """
    if df.empty:
        print(f"[LOAD] {table_name}: 0 filas para procesar.")
        return

    pk_cols = TABLE_PRIMARY_KEYS[table_name]
    cols = list(df.columns)
    non_pk_cols = [c for c in cols if c not in pk_cols]

    prepared = _prepare_df_for_sqlserver(df)
    staging_name = f"#staging_{table_name}"

    quoted_cols = ", ".join(f"[{c}]" for c in cols)
    col_types = _get_table_column_types(conn, table_name)

    # 1. Cargar datos en tabla temporal usando to_sql (evita errores de tipo con MONEY/ODBC)
    conn.execute(text(f"DROP TABLE IF EXISTS {staging_name};"))
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="The provided table name '#staging_",
            category=UserWarning,
        )
        prepared.to_sql(
            name=staging_name,
            con=conn,
            if_exists="replace",
            index=False,
            chunksize=1000,
        )

    # 2. Casteo explícito en la subconsulta USING al tipo exacto de la tabla destino
    typed_select = ", ".join(
        f"CAST([{c}] AS {col_types[c]}) AS [{c}]" if c in col_types else f"[{c}]"
        for c in cols
    )

    # 3. Ejecutar MERGE: actualizar solo si hubo cambios e insertar nuevos
    on_clause = " AND ".join(f"target.[{c}] = source.[{c}]" for c in pk_cols)
    source_cols = ", ".join(f"source.[{c}]" for c in cols)

    if non_pk_cols:
        source_non_pk = ", ".join(f"source.[{c}]" for c in non_pk_cols)
        target_non_pk = ", ".join(f"target.[{c}]" for c in non_pk_cols)
        update_clause = ", ".join(
            f"target.[{c}] = source.[{c}]" for c in non_pk_cols
        )
        matched_clause = (
            f"WHEN MATCHED AND EXISTS (\n"
            f"    SELECT {source_non_pk}\n"
            f"    EXCEPT\n"
            f"    SELECT {target_non_pk}\n"
            f") THEN\n"
            f"    UPDATE SET {update_clause}\n"
        )
    else:
        matched_clause = ""

    merge_sql = (
        f"SET NOCOUNT ON;\n"
        f"DECLARE @actions TABLE (action NVARCHAR(10));\n"
        f"MERGE INTO dbo.[{table_name}] AS target\n"
        f"USING (SELECT {typed_select} FROM {staging_name}) AS source\n"
        f"ON {on_clause}\n"
        f"{matched_clause}"
        f"WHEN NOT MATCHED BY TARGET THEN\n"
        f"    INSERT ({quoted_cols})\n"
        f"    VALUES ({source_cols})\n"
        f"OUTPUT $action INTO @actions;\n"
        f"SELECT action, COUNT(*) AS cnt FROM @actions GROUP BY action;"
    )

    result = conn.execute(text(merge_sql)).fetchall()
    conn.execute(text(f"DROP TABLE IF EXISTS {staging_name};"))

    counts = {row[0]: row[1] for row in result}
    inserted = counts.get("INSERT", 0)
    updated = counts.get("UPDATE", 0)
    unchanged = len(prepared) - inserted - updated
    print(
        f"[LOAD] {table_name}: {inserted} insertadas, "
        f"{updated} actualizadas, {unchanged} sin cambios."
    )


def load_datamarts(
    dw_engine: Engine,
    transformed_data: dict[str, pd.DataFrame],
    datamart: str = "all",
    mode: str = "incremental",
) -> None:
    """
    Inserta o actualiza las dimensiones y tablas de hechos transformadas en SQL Server
    respetando el orden estricto de integridad referencial y conservando las
    restricciones PK / FK creadas por el script DDL.

    Parámetros:
        dw_engine (Engine): Conexión activa de SQLAlchemy hacia AdventureWorks_Datamarts.
        transformed_data (dict[str, pd.DataFrame]): Tablas transformadas desde transform.py.
        datamart (str): 'all', 'internet' o 'reseller'.
        mode (str): 'incremental' (upsert con MERGE sin borrar datos existentes, por defecto)
                    o 'full' (limpieza previa con DELETE y recarga completa).
    """
    if datamart not in ("all", "internet", "reseller"):
        raise ValueError(f"Datamart inválido: {datamart}. Usa 'all', 'internet' o 'reseller'.")
    if mode not in ("incremental", "full"):
        raise ValueError(f"Modo inválido: {mode}. Usa 'incremental' o 'full'.")

    target_tables_map = {
        "all": LOAD_ORDER,
        "internet": INTERNET_TABLES,
        "reseller": RESELLER_TABLES,
    }

    with dw_engine.begin() as conn:
        if mode == "incremental":
            print(f"[LOAD] Modo incremental (MERGE): actualizando sin borrar datos previos ({datamart}).")
            for table_name in target_tables_map[datamart]:
                if table_name in transformed_data:
                    _upsert_dataframe(conn, table_name, transformed_data[table_name])
            return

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
