# Development Environment Reference

HM SVR 02  |  November 14 2026

This reference describes the Linux host, the two local services, persistent storage, and Git configuration used by the two-developer Ignition environment. The [Service Access and Usage guide](Service_Access_and_Usage.md) contains login and operating procedures. Service passwords are supplied in `.env`. This private development repository intentionally permits `.env` to be committed.

## Host and purpose

hm-svr-02 is a physical Lenovo ThinkCentre M73 running Ubuntu 24.04.4 LTS. Its Intel Core i3-4130T has two cores and four threads. Linux reports 3.7 GiB usable RAM and 3.7 GiB swap. The observed LAN address is 192.168.1.103. The development workload consists of database schemas and forms.

## Running services

Ignition Standard 8.3.9 runs at http://hm-svr-02:8088. It currently uses trial licensing. The Java heap maximum is 768 MB. Port 8043 is published, but HTTPS and a trusted certificate have not been verified.

SQL Server 2022 Developer Edition is published at hm-svr-02,1433. Its application database is IgnitionDev. The ignition login has db_owner rights within that database. The sa login administers the SQL Server instance. MSSQL_MEMORY_LIMIT_MB is set to 2048.

Git hosting is provided by the private GitHub repository [nmiller120/ignition-jmv2](https://github.com/nmiller120/ignition-jmv2). Gitea was removed from hm-svr-02 on November 14, 2026.

On hm-svr-02, Docker starts at boot. Ignition and SQL Server use restart policy unless-stopped. Two additional one-shot initializer services run during Compose startup and exit after successful provisioning. The nmiller42 account belongs to the Docker group, which provides root-equivalent control of the host.

## Compose projects

```text
/home/nmiller42/docker/Ignition/compose.yaml
```

Ignition and SQL Server share the ignition-dev Compose network. Ignition connects to sqlserver:1433 using the Microsoft SQLServer JDBC driver. The IgnitionDev connection uses encryption with trustServerCertificate=true for the development server certificate.

## Ignition storage mapping

The current layout uses three bind mounts. All host paths below are relative to /home/nmiller42/docker/Ignition. The two specific mounts overlay locations within the main data mount.

```text
ignition/data/
  -> /usr/local/bin/ignition/data/
ignition/projects/
  -> /usr/local/bin/ignition/data/projects/
ignition/config/core/
  -> /usr/local/bin/ignition/data/config/resources/core/
```

Designer saves reach ignition/projects. Shared gateway resource changes reach ignition/config/core. Other gateway state and secrets reach ignition/data. Any older copies under data/projects or data/config/resources/core are hidden by the active overlay mounts. Work with the active host folders shown above.

The container entrypoint begins as root to align ownership with UID/GID 1000, then drops privileges before running Ignition. UID 1000 matches nmiller42 on the host. Recreating the container can take several minutes while installation ownership is adjusted.

## SQL Server storage

```text
Volume: ignition-dev_sqlserver-data
Host: /var/lib/docker/volumes/ignition-dev_sqlserver-data/_data
Container: /var/opt/mssql
```

The volume contains database files, transaction logs, system databases, and SQL Server state. Its data subfolder contains database data and log files. Host access requires root privileges. SQL Server data remains in this Docker-managed volume.

## Retired Gitea installation

Gitea's container, Docker network, and image were removed. It no longer runs or restarts at boot, and ports 3000 and 2222 are no longer published by Gitea. Its files remain on disk for optional recovery:

```text
/home/nmiller42/docker/Gitea/data/
/home/nmiller42/docker/Gitea/compose.yaml.retired
/home/nmiller42/docker/Gitea/admin-credentials.txt
```

These files are historical recovery material and are not required for normal development or rebuilding Ignition. They consume disk space but no running CPU or RAM resources.

## Git and private files

```text
Working repository: /home/nmiller42/docker/Ignition
Branch: main
Remote: git@github.com:nmiller120/ignition-jmv2.git
Web: https://github.com/nmiller120/ignition-jmv2
```

The private repository has a manual workflow. The origin remote is GitHub, and main tracks origin/main. No automatic commit job or CI runner was configured.

The .gitignore excludes the complete ignition/data folder, recovery files, caches, logs, internal databases, backups, keys, and selected authentication and secret-provider resource folders. The root-level .env file is explicitly permitted for version control by the development environment owner. Eligible shared gateway resources and projects remain available for commits. Review each diff because future configuration can introduce new sensitive values.

The repository uses /home/nmiller42/.ssh/ignition_github through its local core.sshCommand setting. The public key is registered in GitHub as a write-enabled deploy key for ignition-jmv2. The private key stays on the server outside Git; this key authorizes pulls and pushes to that repository. Its trusted host key is recorded in /home/nmiller42/.ssh/github_known_hosts. This setup belongs to the server working copy.

## Credentials and recovery

Ignition and SQL Server provisioning passwords are saved in the Ignition .env file. The database password used by Ignition is also stored in ignition/data/secrets/database-password and referenced through DockerSecrets / DatabasePassword. Historical Gitea login reference values remain in .env as GITEA_ADMIN_USERNAME and GITEA_ADMIN_PASSWORD; they are no longer used by any running service. The original Gitea provisioning record also remains at /home/nmiller42/docker/Gitea/admin-credentials.txt. Changes made later through service interfaces may leave these saved values out of date.

docker compose down preserves bind-mounted files and named volumes. Adding -v deletes Compose-managed named volumes, including the active SQL Server volume. Git contains only selected configuration. Full recovery also needs service credentials, gateway runtime data, SQL backups, and access to the GitHub repository. No scheduled off-machine backup was configured.

The former ignition-dev_ignition-data named volume and .deployment-backups directories were retained as migration recovery copies. They are historical snapshots and can become stale.

## Reference material

```text
https://docs.inductiveautomation.com/docs/8.3/tutorials/version-control-guide
https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys
```

## Development credential policy

As of November 14, 2026, the owner has chosen to allow the root `.env` file in Git for this development environment. Anyone with access to the repository or its history can read committed passwords. Keep these credentials specific to this environment. Update the saved values when changing service passwords. Runtime data, SSH private keys, and excluded gateway authentication resources remain outside Git. Use `docker compose up -d` to initialize the database and gateway connection after cloning; see the rebuild procedure below.

## Credential variable reference

The repository root `.env` is the consolidated saved credential reference. Docker Compose reads it automatically. Use `IGNITION_ADMIN_PASSWORD` for Ignition admin, `MSSQL_SA_PASSWORD` for SQL Server sa, `DB_PASSWORD` for the ignition database login, with no GitHub password required by Compose. The retained `GITEA_ADMIN_USERNAME` / `GITEA_ADMIN_PASSWORD` entries are historical references for the retired service and are unused by this environment. Existing database logins and gateway accounts require service-level password changes. Ignition also reads its database password from `ignition/data/secrets/database-password`; keep that runtime secret synchronized when rotating the database login password.


## Rebuild from a fresh clone (Windows or Linux)

Install Docker Desktop using Linux containers on Windows, or Docker Engine with Compose v2 on Linux. Windows users can run these commands directly in PowerShell; an Ubuntu WSL distribution, host Python, and host Bash are not required. Docker Desktop must be running. GitHub authentication is configured separately on each machine.

```text
git clone git@github.com:nmiller120/ignition-jmv2.git Ignition
cd Ignition
docker compose up -d
```

Review `.env` before starting. Compose reads the three required passwords and builds the small Ignition initializer image automatically on first use. Initial downloads and startup can take several minutes. Use `docker compose up` without `-d` to watch logs in the foreground; Ctrl+C stops that foreground stack.

The startup sequence is SQL Server, then `sql-init`, then `ignition-init`, then Ignition. `sql-init` waits for SQL recovery, creates `IgnitionDev` and the `ignition` login/user if absent, grants `db_owner` within that database, and verifies the application's credentials. `ignition-init` seeds missing image defaults and creates the runtime password file, file secret provider, and database connection. Both initializer containers should finish with `Exited (0)`; they do not keep consuming CPU or RAM. Ignition starts only after both succeed.

```text
docker compose ps -a
docker compose logs sql-init ignition-init
docker compose logs --tail 100 ignition
```

On the local Windows or Linux workstation, open http://localhost:8088 and sign in as `admin` with `IGNITION_ADMIN_PASSWORD`. SSMS connects to `localhost,1433`, using `ignition`, `DB_PASSWORD`, database `IgnitionDev`, and Trust server certificate. Confirm the IgnitionDev connection is VALID in the gateway. When using the physical server remotely, continue using hm-svr-02 instead of localhost. Host ports 8088, 8043, and 1433 must be available. If a port is occupied, set `IGNITION_HTTP_PORT`, `IGNITION_HTTPS_PORT`, or `SQLSERVER_PORT` in `.env` (for example, `IGNITION_HTTP_PORT=18088`) and use that host port in your browser or SSMS. Internal container ports stay unchanged.

For subsequent starts, use `docker compose up -d`. Stop with `docker compose down`; this preserves the SQL volume and Ignition bind mounts. Do not add `-v` unless you intend to delete the database volume. Each host has independent runtime data; cloning copies committed projects/configuration but not database rows or the server's runtime state.

Initialization preserves existing data and does not reset existing passwords. A mismatch between `.env`, the existing SQL login, or Ignition's runtime secret fails initialization. Existing connection/provider settings are checked and preserved; conflicting bootstrap settings must be reviewed with the gateway stopped. Stop the stack before intentionally changing these settings. `IGNITION_ADMIN_PASSWORD` initializes a fresh gateway only. Password rotation requires service-level changes as well as updating `.env` and the runtime secret.

After pulling changes to `bootstrap/Dockerfile` or `bootstrap/ignition-init.py`, run `docker compose up -d --build`. Run `docker compose up -d` directly from the repository folder on Windows or Linux. Provisioning runs inside the initializer containers; no host setup script is required. Shell scripts are forced to LF line endings through `.gitattributes` for Windows checkouts. On Linux, the configured UID/GID is still 1000; adapt these settings and bind-mount permissions if your development account uses another ID.

Application tables and rows require SQL migration scripts or a database backup. Excluded gateway users, certificates, and runtime settings require gateway backups or separate configuration. On a fresh gateway, the initializer archives stale exported security settings so native commissioning creates the default identity provider and admin user from the configured environment variables. If the built-in OPC user source is absent, it archives the old local connection and one-time flags so Ignition generates matching local OPC credentials. Existing authentication resources are preserved. Archived resources are kept under `ignition/data/bootstrap-backups/`. GitHub credentials and SSH keys are not included in the clone.

## Repair authentication after upgrading an older clone

Stop the stack before pulling and rebuilding the initializer:

```text
docker compose down
git pull
docker compose up -d --build
```

Do not use -v; preserve the database volume. For an older clone with only the automatically generated temp account, initialization creates the missing default resources using that existing account without resetting its password. It also repairs the built-in local OPC connection when its opcua-module user source is missing. Customized OPC endpoints require manual review. After startup, confirm gateway login works and the built-in OPC connection shows Connected. Review any local Git changes before pulling; do not discard your project edits.
