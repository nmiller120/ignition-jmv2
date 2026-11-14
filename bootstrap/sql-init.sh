#!/usr/bin/env bash
set -euo pipefail
: "${MSSQL_SA_PASSWORD:?Required}" "${DB_PASSWORD:?Required}"
if [[ "$DB_PASSWORD" == *$'\n'* || "$DB_PASSWORD" == *$'\r'* || ${#DB_PASSWORD} -gt 128 ]]; then
  echo 'DB_PASSWORD must be a single line of at most 128 characters.' >&2
  exit 1
fi
sqlcmd=/opt/mssql-tools18/bin/sqlcmd
export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"
# SELECT 1 health checks can succeed before an existing database has recovered.
ready=false
for ((attempt=0; attempt<60; attempt++)); do
  if "$sqlcmd" -S sqlserver -U sa -C -b -x -l 5 -t 15 -Q "IF DB_ID(N'IgnitionDev') IS NOT NULL EXEC(N'USE [IgnitionDev]; SELECT 1;');" >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 5
done
if [[ "$ready" != true ]]; then
  echo 'SQL Server/database did not become ready. Check credentials and SQL Server logs.' >&2
  exit 1
fi
# SQL literals escape apostrophes; -x disables sqlcmd variable substitution.
escaped=${DB_PASSWORD//\'/\'\'}
if ! "$sqlcmd" -S sqlserver -U sa -C -b -x -l 10 -t 60 >/dev/null 2>&1 <<SQL
IF DB_ID(N'IgnitionDev') IS NULL CREATE DATABASE [IgnitionDev];
GO
IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name=N'ignition')
  CREATE LOGIN [ignition] WITH PASSWORD=N'$escaped', CHECK_POLICY=ON;
GO
USE [IgnitionDev];
IF USER_ID(N'ignition') IS NULL CREATE USER [ignition] FOR LOGIN [ignition];
IF IS_ROLEMEMBER(N'db_owner', N'ignition') <> 1 ALTER ROLE [db_owner] ADD MEMBER [ignition];
GO
SQL
then
  echo 'Database provisioning failed. Check SQL Server logs; credential-bearing SQL is suppressed.' >&2
  exit 1
fi
export SQLCMDPASSWORD="$DB_PASSWORD"
if ! "$sqlcmd" -S sqlserver -U ignition -d IgnitionDev -C -b -x -l 10 -Q 'SELECT 1' >/dev/null 2>&1; then
  echo 'Application login verification failed. DB_PASSWORD must match the existing login; existing passwords are not reset.' >&2
  exit 1
fi
echo 'IgnitionDev database and ignition login verified.'
