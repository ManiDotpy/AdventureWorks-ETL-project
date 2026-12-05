#!/bin/bash
# Initializes the SQL Server container with three databases:
#   - AdventureWorks2025        (OLTP source, restored from backup)
#   - AdventureWorksDW2025      (official Microsoft DW, restored from backup)
#   - AdventureWorks_Datamarts  (ETL target, created empty from sql/create_datamarts.sql)
# Each step is skipped when the database already exists, so restarting the
# stack never overwrites data.
set -euo pipefail

DB_HOST="${DB_HOST:-sqlserver}"
BACKUP_DIR="/var/opt/mssql/backup"
DATA_DIR="/var/opt/mssql/data"

SQLCMD=""
for candidate in /opt/mssql-tools18/bin/sqlcmd /opt/mssql-tools/bin/sqlcmd; do
  if [ -x "$candidate" ]; then SQLCMD="$candidate"; break; fi
done
if [ -z "$SQLCMD" ]; then
  echo "[init] sqlcmd not found in image" >&2
  exit 1
fi

run_sql() {
  "$SQLCMD" -S "$DB_HOST" -U sa -P "$MSSQL_SA_PASSWORD" -C -b "$@"
}

db_exists() {
  local count
  count="$(run_sql -h -1 -W -Q "SET NOCOUNT ON; SELECT COUNT(*) FROM sys.databases WHERE name = N'$1';" | tr -d '[:space:]')"
  [ "$count" = "1" ]
}

restore_db() {
  local db="$1" bak="$BACKUP_DIR/$2"

  if db_exists "$db"; then
    echo "[init] $db already exists, skipping restore"
    return
  fi

  echo "[init] Restoring $db from $bak"
  local moves="" data_index=0 logical physical type ext
  while IFS='|' read -r logical physical type _; do
    [ -z "$logical" ] && continue
    case "$type" in
      D)
        if [ "$data_index" -eq 0 ]; then ext="mdf"; else ext="ndf"; fi
        data_index=$((data_index + 1))
        moves+="MOVE N'$logical' TO N'$DATA_DIR/${db}_${logical}.$ext', "
        ;;
      L) moves+="MOVE N'$logical' TO N'$DATA_DIR/${db}_${logical}.ldf', " ;;
      *) moves+="MOVE N'$logical' TO N'$DATA_DIR/${db}_${logical}', " ;;
    esac
  done < <(run_sql -h -1 -W -s '|' -Q "SET NOCOUNT ON; RESTORE FILELISTONLY FROM DISK = N'$bak';")

  run_sql -Q "RESTORE DATABASE [$db] FROM DISK = N'$bak' WITH ${moves}RECOVERY, STATS = 25;"
  echo "[init] $db restored"
}

restore_db "AdventureWorks2025" "AdventureWorks2025.bak"
restore_db "AdventureWorksDW2025" "AdventureWorksDW2025.bak"

# The DDL script drops and recreates tables, so it only runs on first start.
if db_exists "AdventureWorks_Datamarts"; then
  echo "[init] AdventureWorks_Datamarts already exists, skipping DDL"
else
  echo "[init] Creating empty AdventureWorks_Datamarts"
  run_sql -i /sql/create_datamarts.sql
  echo "[init] AdventureWorks_Datamarts created"
fi

echo "[init] Done"
