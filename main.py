import os
from pathlib import Path
import urllib
from sqlalchemy import create_engine

# Importamos las funciones desde el paquete ETL (reconocido gracias a ETL/__init__.py)
from ETL.extract import extract_oltp_tables
from ETL.transform import transform_data
from ETL.load import load_datamarts


def load_env_file(env_path: Path = Path(".env")) -> None:
    """
    Carga variables clave=valor desde un archivo .env local sin requerir
    dependencias externas, para que cada integrante configure su SQL Server
    sin generar conflictos en Git.
    """
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_sqlserver_engine(server: str, database: str, driver: str = "ODBC Driver 17 for SQL Server"):
    """
    Construye y retorna un motor de conexión SQLAlchemy para SQL Server
    utilizando autenticación de Windows (Trusted_Connection=yes).
    """
    # Codificamos los parámetros ODBC en formato URL seguro para SQLAlchemy
    params = urllib.parse.quote_plus(
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"Trusted_Connection=yes;"
        f"TrustServerCertificate=yes;"
    )

    # fast_executemany=True acelera drásticamente las inserciones masivas en SQL Server
    return create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)


def run_etl():
    """
    Orquesta la ejecución secuencial del pipeline completo:
    Extracción (OLTP) -> Transformación (Pandas) -> Carga (Datamarts).
    """
    # Cargamos configuración local desde .env (si existe)
    load_env_file()

    # Parámetros de conexión (cada integrante los ajusta en su .env local)
    SERVER = os.getenv("SQL_SERVER", r"localhost\SQLEXPRESS")
    OLTP_DB = os.getenv("OLTP_DB", "AdventureWorks2025")
    DW_DB = os.getenv("DW_DB", "AdventureWorks_Datamarts")
    ODBC_DRIVER = os.getenv("ODBC_DRIVER", "ODBC Driver 17 for SQL Server")

    # 1. Inicializar conexiones a origen y destino
    oltp_engine = get_sqlserver_engine(SERVER, OLTP_DB, ODBC_DRIVER)
    dw_engine = get_sqlserver_engine(SERVER, DW_DB, ODBC_DRIVER)

    # 2. Ejecutar las 3 fases del ETL en cadena
    raw_data = extract_oltp_tables(oltp_engine)     # Fase E: Extraer datos crudos
    clean_data = transform_data(raw_data)           # Fase T: Limpiar y modelar
    load_datamarts(dw_engine, clean_data)           # Fase L: Cargar en SQL destino

    print("Pipeline ETL finalizado con éxito.")


# Punto de entrada estándar: garantiza que run_etl() solo se ejecute al correr main.py directamente
if __name__ == "__main__":
    run_etl()