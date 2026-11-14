# Development Environment Reference

HM SVR 02  |  November 13 2026

This reference describes the Linux host, the three services, persistent storage, and Git configuration used by the two-developer Ignition environment. The [Service Access and Usage guide](Service_Access_and_Usage.md) contains login and operating procedures. Service passwords are supplied separately in `passwords.txt`, which is excluded from Git.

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

The .gitignore excludes .env, password text files, the complete ignition/data folder, recovery files, caches, logs, internal databases, backups, keys, and selected authentication and secret-provider resource folders. Eligible shared gateway resources and projects remain available for commits. Review each diff because future configuration can introduce new sensitive values.

The repository uses /home/nmiller42/.ssh/ignition_gitea through its local core.sshCommand setting. The public key is registered as a write-enabled deploy key for this repository. Its trusted host key is recorded in /home/nmiller42/.ssh/gitea_known_hosts. This setup belongs to the server working copy.

## Credentials and recovery

Ignition and SQL Server provisioning passwords are saved in the Ignition .env file. The database password used by Ignition is also stored in ignition/data/secrets/database-password and referenced through DockerSecrets / DatabasePassword. Gitea provisioning credentials are saved in /home/nmiller42/docker/Gitea/admin-credentials.txt. Changes made later through service interfaces may leave these saved values out of date.

docker compose down preserves bind-mounted files and named volumes. Adding -v deletes Compose-managed named volumes, including the active SQL Server volume. Git contains only selected configuration. Full recovery also needs service credentials, gateway runtime data, SQL backups, and Gitea data. No scheduled off-machine backup was configured.

The former ignition-dev_ignition-data named volume and .deployment-backups directories were retained as migration recovery copies. They are historical snapshots and can become stale.

## Reference material

```text
https://docs.inductiveautomation.com/docs/8.3/tutorials/version-control-guide
https://docs.gitea.com/installation/install-with-docker/
```
