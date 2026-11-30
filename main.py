import urllib
from sqlalchemy import create_engine

# Importamos las funciones desde el paquete ETL (reconocido gracias a ETL/__init__.py)
from ETL.extract import extract_oltp_tables
from ETL.transform import transform_data
from ETL.load import load_datamarts


def get_sqlserver_engine(server: str, database: str):
    """
    Construye y retorna un motor de conexión SQLAlchemy para SQL Server
    utilizando autenticación de Windows (Trusted_Connection=yes).
    """
    # Codificamos los parámetros ODBC en formato URL seguro para SQLAlchemy
    params = urllib.parse.quote_plus(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"Trusted_Connection=yes;"
    )

    # fast_executemany=True acelera drásticamente las inserciones masivas en SQL Server
    return create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)


def run_etl():
    """
    Orquesta la ejecución secuencial del pipeline completo:
    Extracción (OLTP) -> Transformación (Pandas) -> Carga (Datamarts).
    """
    # Parámetros de conexión (ajustar según el nombre de instancia de cada integrante)
    SERVER = "localhost"
    OLTP_DB = "AdventureWorks2022"        # Base de datos operacional origen
    DW_DB = "AdventureWorks_Datamarts"    # Base de datos destino para los 2 datamarts

    # 1. Inicializar conexiones a origen y destino
    oltp_engine = get_sqlserver_engine(SERVER, OLTP_DB)
    dw_engine = get_sqlserver_engine(SERVER, DW_DB)

    # 2. Ejecutar las 3 fases del ETL en cadena
    raw_data = extract_oltp_tables(oltp_engine)     # Fase E: Extraer datos crudos
    clean_data = transform_data(raw_data)           # Fase T: Limpiar y modelar
    load_datamarts(dw_engine, clean_data)           # Fase L: Cargar en SQL destino

    print("Pipeline ETL finalizado con éxito.")


# Punto de entrada estándar: garantiza que run_etl() solo se ejecute al correr main.py directamente
if __name__ == "__main__":
    run_etl()