# SQL Server local (Docker)

Contenedor de SQL Server 2025 (Developer) con las tres bases del proyecto.

## Conexión

Las tres bases viven en la misma instancia, así que comparten servidor, puerto y credenciales.

| Parámetro   | Valor              |
|-------------|--------------------|
| Servidor    | `localhost,1433`   |
| Puerto      | `1433`             |
| Usuario     | `sa`               |
| Contraseña  | `SqlServer_2026!`  |
| Autenticación | SQL Server (no Windows) |
| Certificado | Marcar *Trust server certificate* (`TrustServerCertificate=yes`) |

## Bases de datos

| Base                       | Rol                                    | Origen                        |
|----------------------------|----------------------------------------|-------------------------------|
| `AdventureWorks2025`       | OLTP, fuente del ETL                    | `backup/AdventureWorks2025.bak` |
| `AdventureWorksDW2025`     | DW oficial de Microsoft (referencia)   | `backup/AdventureWorksDW2025.bak` |
| `AdventureWorks_Datamarts` | DW generado por el ETL (inicia vacío)  | `../sql/create_datamarts.sql` |

## Ejemplos de conexión

**SSMS / Azure Data Studio:** servidor `localhost,1433`, autenticación SQL Server, usuario `sa`, contraseña de la tabla, y activar *Trust server certificate*.

**Cadena ODBC (pyodbc):**

```text
DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost,1433;DATABASE=AdventureWorks2025;UID=sa;PWD=SqlServer_2026!;TrustServerCertificate=yes;
```

Cambiar `DATABASE` por la base que se necesite.

**sqlcmd dentro del contenedor:**

```bash
docker exec -it sqlserver-db /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P 'SqlServer_2026!' -C
```

## Requisitos previos

1. **Docker Desktop** instalado y corriendo.
2. Los backups oficiales de Microsoft copiados en `docker/backup/` (no se suben a Git por su tamaño):
   - `AdventureWorks2025.bak`
   - `AdventureWorksDW2025.bak`

   Se descargan desde [AdventureWorks sample databases](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure).

## Conectar el ETL al contenedor

En el `.env` de la raíz del proyecto:

```env
SQL_SERVER=localhost,1433
OLTP_DB=AdventureWorks2025
DW_DB=AdventureWorks_Datamarts
ODBC_DRIVER=ODBC Driver 18 for SQL Server
SQL_USER=sa
SQL_PASSWORD=SqlServer_2026!
```

Requiere **ODBC Driver 17 o 18 for SQL Server** instalado en el equipo. El driver `SQL Server` que trae Windows no es compatible con SQLAlchemy.

## Uso

Ejecutar desde esta carpeta (`docker/`):

```bash
docker compose up -d        # levanta SQL Server y crea las bases si no existen
docker compose down         # detiene el contenedor, conserva los datos
docker compose down -v      # borra los datos; el siguiente "up" restaura todo desde cero
```

El restore de los `.bak` se hace solo la primera vez (volumen vacío). En arranques posteriores el contenedor `db-init` detecta que las bases existen y no las toca.
