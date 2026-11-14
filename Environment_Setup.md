# Development Environment Reference

HM SVR 02  |  November 13 2026

This reference describes the Linux host, the three services, persistent storage, and Git configuration used by the two-developer Ignition environment. The [Service Access and Usage guide](Service_Access_and_Usage.md) contains login and operating procedures. Service passwords are supplied in `.env`. This private development repository intentionally permits `.env` to be committed.

## Host and purpose

hm-svr-02 is a physical Lenovo ThinkCentre M73 running Ubuntu 24.04.4 LTS. Its Intel Core i3-4130T has two cores and four threads. Linux reports 3.7 GiB usable RAM and 3.7 GiB swap. The observed LAN address is 192.168.1.103. The development workload consists of database schemas and forms.

## Running services

Ignition Standard 8.3.9 runs at http://hm-svr-02:8088. It currently uses trial licensing. The Java heap maximum is 768 MB. Port 8043 is published, but HTTPS and a trusted certificate have not been verified.

SQL Server 2022 Developer Edition is published at hm-svr-02,1433. Its application database is IgnitionDev. The ignition login has db_owner rights within that database. The sa login administers the SQL Server instance. MSSQL_MEMORY_LIMIT_MB is set to 2048.

Gitea runs at http://hm-svr-02:3000 and provides Git SSH on port 2222. It uses SQLite. Registration and Actions are disabled. The installed binary reported version 28.3.0. Compose pins the downloaded image by digest.

Docker starts at boot. All three services use restart policy unless-stopped. The nmiller42 account belongs to the Docker group, which provides root-equivalent control of the host.

## Compose projects

```text
/home/nmiller42/docker/Ignition/compose.yaml
/home/nmiller42/docker/Gitea/compose.yaml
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

## Gitea storage

```text
/home/nmiller42/docker/Gitea/data/ -> /data
```

This persistent directory holds Gitea configuration, its SQLite database, hosted repositories, SSH host keys, and application state. It must be included in an environment backup.

## Git and private files

```text
Working repository: /home/nmiller42/docker/Ignition
Branch: main
Remote: ssh://git@hm-svr-02:2222/nmiller42/Ignition.git
Web: http://hm-svr-02:3000/nmiller42/Ignition
```

The private repository has a manual workflow. The local repository contained commit 2309f64, titled Iniitial Ignition configuration, when this package was prepared. No automatic commit job or CI runner was configured.

The .gitignore excludes the complete ignition/data folder, recovery files, caches, logs, internal databases, backups, keys, and selected authentication and secret-provider resource folders. Root-level .env are explicitly permitted for version control by the development environment owner. Eligible shared gateway resources and projects remain available for commits. Review each diff because future configuration can introduce new sensitive values.

The repository uses /home/nmiller42/.ssh/ignition_gitea through its local core.sshCommand setting. The public key is registered as a write-enabled deploy key for this repository. Its trusted host key is recorded in /home/nmiller42/.ssh/gitea_known_hosts. This setup belongs to the server working copy.

## Credentials and recovery

Ignition and SQL Server provisioning passwords are saved in the Ignition .env file. The database password used by Ignition is also stored in ignition/data/secrets/database-password and referenced through DockerSecrets / DatabasePassword. Gitea login reference values are included in .env as GITEA_ADMIN_USERNAME and GITEA_ADMIN_PASSWORD. The original Gitea provisioning record also remains at /home/nmiller42/docker/Gitea/admin-credentials.txt. Changes made later through service interfaces may leave these saved values out of date.

docker compose down preserves bind-mounted files and named volumes. Adding -v deletes Compose-managed named volumes, including the active SQL Server volume. Git contains only selected configuration. Full recovery also needs service credentials, gateway runtime data, SQL backups, and Gitea data. No scheduled off-machine backup was configured.

The former ignition-dev_ignition-data named volume and .deployment-backups directories were retained as migration recovery copies. They are historical snapshots and can become stale.

## Reference material

```text
https://docs.inductiveautomation.com/docs/8.3/tutorials/version-control-guide
https://docs.gitea.com/installation/install-with-docker/
```

## Development credential policy

As of November 14, 2026, the owner has chosen to allow the root `.env` files in Git for this development environment. Anyone with access to the repository or its history can read committed passwords. Keep these credentials specific to this environment. Update the saved values when changing service passwords. Runtime data, SSH private keys, and excluded gateway authentication resources remain outside Git. Use `./setup.sh` to initialize the database and gateway connection after cloning; see the rebuild procedure below.

## Credential variable reference

The repository root `.env` is the consolidated saved credential reference. Docker Compose reads it automatically. Use `IGNITION_ADMIN_PASSWORD` for Ignition admin, `MSSQL_SA_PASSWORD` for SQL Server sa, `DB_PASSWORD` for the ignition database login, and `GITEA_ADMIN_USERNAME` / `GITEA_ADMIN_PASSWORD` for Gitea. The Gitea entries document the existing account and are not applied by Compose. Existing database logins and gateway accounts require service-level password changes. Ignition also reads its database password from `ignition/data/secrets/database-password`; keep that runtime secret synchronized when rotating the database login password.


## Rebuild from a fresh clone

On a Linux host with Docker Engine, Docker Compose v2, Python 3, and Git installed, clone this repository using your Gitea account or SSH key. The current Compose file expects host UID/GID 1000 and available ports 8088, 8043, and 1433. The host account must have access to Docker.

```bash
git clone ssh://git@hm-svr-02:2222/nmiller42/Ignition.git Ignition
cd Ignition
chmod +x setup.sh
./setup.sh
```

Review `.env` before running. The script uses Docker Compose's environment parser, starts SQL Server, creates `IgnitionDev` and the `ignition` login when absent, grants that login `db_owner` in `IgnitionDev`, and verifies its password. It seeds missing Ignition runtime files, writes the database password from `DB_PASSWORD` to the runtime secret file, and configures the `DockerSecrets` provider and `IgnitionDev` connection. It then waits for Ignition to be healthy and verifies a database session from the gateway. First startup can take several minutes.

You can rerun `./setup.sh`. Existing databases are retained, and existing login passwords are checked rather than reset. The script stops and starts Ignition when applying its connection configuration, so run it when a short interruption is acceptable. An error exits with a nonzero status; inspect `docker compose ps` and service logs before retrying. Normal daily startup remains `docker compose up -d`.

`IGNITION_ADMIN_PASSWORD` initializes a new gateway admin account; editing it does not reset an existing account. `MSSQL_SA_PASSWORD` must match an existing SQL volume. `DB_PASSWORD` must match an existing `ignition` login. Shell environment overrides follow normal Compose precedence.

This reconstructs the base database, login, connection, and committed Ignition configuration/projects. Application tables and rows require SQL migration scripts or a database backup. Excluded gateway users, certificates, and runtime settings require gateway backups or separate configuration. Gitea itself and its accounts are managed separately; its `.env` entries are a login reference only. Commit and push `setup.sh`, `.env`, and the updated guides manually before rebuilding from a clone. Git SSH credentials are specific to each machine and are not included in the clone.

Fresh-clone test note: the tracked OPC UA connection refers to the excluded `opcua-module` user source. A fresh gateway may log an OPC UA authentication warning until that user source/connection is restored or configured. Database connectivity is verified independently by `setup.sh`.
