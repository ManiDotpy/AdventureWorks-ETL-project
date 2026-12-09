import argparse
import os
from pathlib import Path
import urllib
from sqlalchemy import create_engine

# ETL
from ETL.extract import extract_oltp_tables
from ETL.transform import transform_data
from ETL.load import load_datamarts


def load_env_file(env_path: Path = Path(".env")) -> None:
    """
    Carga desde un archivo .env local sin requerir
    dependencias externas, para que cada integrante configure su sql server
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


def get_sqlserver_engine(
    server: str,
    database: str,
    driver: str = "ODBC Driver 17 for SQL Server",
    user: str | None = None,
    password: str | None = None,
):
    """
    Construye y retorna un motor de conexión SQLAlchemy para SQL Server.
    Usa autenticación SQL (UID/PWD) si se proveen usuario y contraseña;
    de lo contrario, autenticación de Windows (Trusted_Connection=yes).
    """
    if user and password:
        auth = f"UID={user};PWD={{{password}}};"
    else:
        auth = "Trusted_Connection=yes;"

    # Codificamos los parámetros ODBC en formato URL seguro para SQLAlchemy
    params = urllib.parse.quote_plus(
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"{auth}"
        f"TrustServerCertificate=yes;"
    )

    # fast_executemany=True acelera drásticamente las inserciones masivas en SQL Server
    return create_engine(
        f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True
    )


def parse_args() -> argparse.Namespace:
    """Permite ejecutar ambos datamarts juntos o uno específico desde la terminal."""
    parser = argparse.ArgumentParser(
        description=(
            "Pipeline ETL de AdventureWorks OLTP hacia los datamarts "
            "Internet Sales y Reseller Sales en SQL Server."
        )
    )
    parser.add_argument(
        "--datamart",
        choices=["all", "internet", "reseller"],
        default="all",
        help=(
            "Selecciona qué datamart ejecutar: "
            "'all' (ambos, por defecto), 'internet' (solo Internet Sales) "
            "o 'reseller' (solo Reseller Sales)."
        ),
    )
    parser.add_argument(
        "--mode",
        choices=["incremental", "full"],
        default="incremental",
        help=(
            "Modo de carga en el DW: "
            "'incremental' (actualiza e inserta sin borrar datos existentes, por defecto) "
            "o 'full' (borra y recarga las tablas seleccionadas)."
        ),
    )
    return parser.parse_args()


def run_etl(datamart: str = "all", mode: str = "incremental"):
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
    # Opcionales: si se definen, se usa autenticación SQL (ej. contenedor Docker)
    SQL_USER = os.getenv("SQL_USER")
    SQL_PASSWORD = os.getenv("SQL_PASSWORD")

    print(f"=== Iniciando pipeline ETL | Datamart: {datamart} | Modo: {mode} ===")
    print(f"Origen: {SERVER} / {OLTP_DB} -> Destino: {SERVER} / {DW_DB}")

    # 1. Inicializar conexiones a origen y destino
    oltp_engine = get_sqlserver_engine(
        SERVER, OLTP_DB, ODBC_DRIVER, SQL_USER, SQL_PASSWORD
    )
    dw_engine = get_sqlserver_engine(
        SERVER, DW_DB, ODBC_DRIVER, SQL_USER, SQL_PASSWORD
    )

    # 2. Ejecutar las 3 fases del ETL en cadena
    raw_data = extract_oltp_tables(oltp_engine, datamart=datamart)
    clean_data = transform_data(raw_data, datamart=datamart)
    load_datamarts(dw_engine, clean_data, datamart=datamart, mode=mode)

    print(f"=== Pipeline ETL ({datamart}, {mode}) finalizado con éxito. ===")


# Punto de entrada estándar: garantiza que run_etl() solo se ejecute al correr main.py directamente
if __name__ == "__main__":
    args = parse_args()
    run_etl(datamart=args.datamart, mode=args.mode)
