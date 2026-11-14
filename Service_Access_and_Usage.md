# Service Access and Daily Operations

HM SVR 02  |  November 14 2026

Use this guide to connect from Windows, develop in Ignition and SQL Server, and commit and push changes manually to GitHub. Commands identify their intended machine. Consult .env for the saved service passwords and the [Environment Setup reference](Environment_Setup.md) for storage details.

## Connect to Linux from Windows PowerShell

```text
ssh -i "$env:USERPROFILE\.ssh\ignition_deploy_v2" nmiller42@hm-svr-02
```

This is the verified passwordless SSH key on Nick's workstation. Port 22 is the Linux login port. The Linux account password remains user-managed and is not included in the package. Type exit to return to Windows PowerShell. Other developers should use their own SSH keys and accounts.

## Log in to Ignition

Open http://hm-svr-02:8088 in a browser and log in as admin using .env. Use Launch Designer, or install the Designer Launcher from the gateway. Add this gateway in the launcher and open or create your development project. Save Designer changes before reviewing them with Git.

Under Connections > Databases > Connections, IgnitionDev should show VALID. Trial mode has a time limit and may require a trial reset through the gateway for continued development. No production license was activated.

## Connect with SSMS on Windows

```text
Server type: Database Engine
Server name: hm-svr-02,1433
Authentication: SQL Server Authentication
Login: ignition
Database: IgnitionDev
Encryption: Mandatory
Trust server certificate: Checked
```

Use the ignition password for development within IgnitionDev. Use sa and its separate password for server administration. The comma in the SSMS server address separates the host and port. If name resolution fails, use 192.168.1.103,1433 while that address remains assigned to the server.

## Access GitHub

Open [nmiller120/ignition-jmv2](https://github.com/nmiller120/ignition-jmv2) and sign in with your GitHub account. This repository is private; grant the second developer access through its GitHub collaborator settings. GitHub credentials are separate from the service passwords in `.env`.

On hm-svr-02, origin is `git@github.com:nmiller120/ignition-jmv2.git`. Git uses the server's `/home/nmiller42/.ssh/ignition_github` private key through the repository-local `core.sshCommand`. Its public key is registered as a write-enabled GitHub deploy key. The key allows this server to pull and push to this repository without an interactive GitHub login. Removing the key in GitHub revokes this access. Other computers need their own authorized SSH key; this local Git configuration is not copied by cloning.

Gitea has been removed. Its previous web interface on port 3000 and Git SSH endpoint on port 2222 are no longer available. Retained recovery files are listed in the environment reference.

## Set your commit identity

Run these commands inside the Linux SSH session. Substitute your actual name and email. These settings apply to this working repository.

```text
cd /home/nmiller42/docker/Ignition
git config user.name "Your Name"
git config user.email "your@email.com"
git remote -v
git status
```

## Review and commit changes manually

Save in Designer first. Review changed and newly created files before staging. git diff shows changes to tracked files. Inspect untracked files listed by git status separately.

```text
cd /home/nmiller42/docker/Ignition
git status
git diff
git add .
git diff --cached --stat
git diff --cached
git commit -m "Describe your change"
git push -u origin main
```

After upstream tracking is established, use git push. Refresh the repository in GitHub to see the commit and file differences. A successful commit saves history locally. A successful push sends that history to GitHub.

## Working with two developers

Coordinate commits when sharing this server working directory. Git stages all filesystem changes you select, including changes saved by another developer. Separate developer clones and branches provide independent Git working areas. SQL schema changes made in SSMS are stored in SQL Server. Save schema or migration scripts inside the repository when you want those changes represented in Git.

## Check and manage services

Run these commands in the Linux SSH session. Select the appropriate Compose directory before managing a service.

```text
cd /home/nmiller42/docker/Ignition
docker compose ps
docker compose logs --tail 100 ignition
docker compose logs --tail 100 sqlserver
docker compose restart ignition
docker compose up -d
```

docker compose down stops and removes that stack's containers while retaining its persistent data. docker compose up -d recreates the containers. Adding -v to down deletes named volumes and would remove SQL Server data. Container restart and recreation can interrupt active sessions.

## Common checks

Git permission denied. Run git remote -v and git config --get core.sshCommand from the Ignition directory. Confirm origin is `git@github.com:nmiller120/ignition-jmv2.git`, the configured key is `/home/nmiller42/.ssh/ignition_github`, and its public key is still enabled with write access in GitHub repository Settings > Deploy keys. Nick's Windows SSH key is used to log into Linux.

Push rejected because the remote advanced. Use git fetch origin and inspect the changes. Resolve the divergence before pushing. Coordinate any merge or branch checkout that changes files used by the live gateway.

Changes pulled into gateway files. Ignition may require Scan File System in Platform > System > Projects for projects and Platform > System > Modes for configuration. Branch changes can affect the running development gateway.

Database connection faulted. Check SQL Server container health and Ignition's connection details. The gateway uses sqlserver:1433 internally. SSMS uses hm-svr-02,1433 externally.

Slow startup. Check docker compose logs and free -h. Container recreation may spend time updating file ownership. The host has limited RAM and uses swap.

Password mismatch. .env contains saved provisioning values. A later password change may require updating the corresponding application configuration and this private record.

## Backup scope

Keep off-machine copies of gateway backups and private gateway files, SQL Server backups, and an independent copy of the Git repository. Use service-aware backups or stop the relevant service before a filesystem copy. A live copy of database files may be inconsistent. Git history covers committed files and does not capture SQL database rows, all gateway state, or uncommitted work.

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
