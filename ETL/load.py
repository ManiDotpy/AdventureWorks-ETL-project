import pandas as pd
from sqlalchemy.engine import Engine


def load_datamarts(dw_engine: Engine, transformed_data: dict[str, pd.DataFrame]) -> None:
    """
    Inserta las dimensiones y tablas de hechos transformadas en la base de datos
    SQL Server destino respetando el orden de integridad referencial.

    Parámetros:
        dw_engine (Engine): Conexión activa de SQLAlchemy hacia la BD destino (Datamarts).
        transformed_data (dict[str, pd.DataFrame]): Tablas transformadas desde transform.py.
    """
    # Orden estricto de carga para evitar errores de llaves foráneas (FK):
    # 1. Dimensiones independientes (ej. DimProductCategory, DimDate, DimCurrency)
    # 2. Dimensiones dependientes en jerarquía copo de nieve (ej. DimProductSubcategory -> DimProduct)
    # 3. Tablas de hechos al final (FactInternetSales, FactResellerSales)
    load_order = [
        "DimProductCategory",
        # Agregar aquí el resto de dimensiones en orden jerárquico
        "FactInternetSales",
        "FactResellerSales",
    ]

    # Recorremos la lista en orden y escribimos cada DataFrame en SQL Server
    for table_name in load_order:
        if table_name in transformed_data:
            df = transformed_data[table_name]

            # to_sql inserta el DataFrame directamente en la tabla SQL destino
            df.to_sql(
                name=table_name,
                con=dw_engine,
                if_exists="replace",  # 'replace' recrea la tabla; usar 'append' cuando ya existan PK/FK en SQL
                index=False,          # Evita que Pandas cree una columna extra con el índice del DataFrame
                chunksize=1000,       # Inserta en lotes de 1000 filas para optimizar memoria y velocidad
            )
            print(f"[LOAD] {table_name}: {len(df)} filas cargadas.")