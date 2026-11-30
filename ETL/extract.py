import pandas as pd
from sqlalchemy.engine import Engine


def extract_oltp_tables(oltp_engine: Engine) -> dict[str, pd.DataFrame]:
    """
    Extrae las tablas necesarias desde la base de datos operacional (AdventureWorks OLTP)
    y las almacena en memoria como DataFrames de Pandas dentro de un diccionario.

    Parámetros:
        oltp_engine (Engine): Conexión activa de SQLAlchemy hacia la BD operacional.

    Retorna:
        dict[str, pd.DataFrame]: Diccionario donde cada clave es un alias de la tabla
                                 y su valor es el DataFrame con los datos extraídos.
    """
    # Diccionario con las consultas SQL hacia los esquemas operacionales (Sales, Production, etc.)
    # Aquí se deben agregar las demás tablas necesarias para completar las dimensiones
    queries = {
        "sales_header": "SELECT * FROM Sales.SalesOrderHeader",          # Encabezados de pedidos
        "sales_detail": "SELECT * FROM Sales.SalesOrderDetail",          # Detalle por línea de producto
        "products": "SELECT * FROM Production.Product",                  # Catálogo de productos
        "subcategories": "SELECT * FROM Production.ProductSubcategory",  # Subcategorías de productos
        "categories": "SELECT * FROM Production.ProductCategory",        # Categorías principales
        "customers": "SELECT * FROM Sales.Customer",                     # Clientes registrados
        "territories": "SELECT * FROM Sales.SalesTerritory",             # Territorios de venta
    }

    # Diccionario vacío donde guardaremos cada tabla extraída en memoria
    extracted_data = {}

    # Iteramos sobre cada consulta, la ejecutamos en SQL Server y guardamos el resultado
    for table_name, query in queries.items():
        # pd.read_sql ejecuta el SELECT y convierte directamente la respuesta en un DataFrame
        extracted_data[table_name] = pd.read_sql(query, oltp_engine)
        print(f"[EXTRACT] {table_name}: {len(extracted_data[table_name])} filas extraídas.")

    return extracted_data