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

As of November 14, 2026, the owner has chosen to allow the root `.env` file in Git for this development environment. Anyone with access to the repository or its history can read committed passwords. Keep these credentials specific to this environment. Update the saved values when changing service passwords. Runtime data, SSH private keys, and excluded gateway authentication resources remain outside Git. Use `./setup.sh` to initialize the database and gateway connection after cloning; see the rebuild procedure below.

## Credential variable reference

The repository root `.env` is the consolidated saved credential reference. Docker Compose reads it automatically. Use `IGNITION_ADMIN_PASSWORD` for Ignition admin, `MSSQL_SA_PASSWORD` for SQL Server sa, `DB_PASSWORD` for the ignition database login, with no GitHub password required by Compose. The retained `GITEA_ADMIN_USERNAME` / `GITEA_ADMIN_PASSWORD` entries are historical references for the retired service and are unused by this environment. Existing database logins and gateway accounts require service-level password changes. Ignition also reads its database password from `ignition/data/secrets/database-password`; keep that runtime secret synchronized when rotating the database login password.


## Rebuild from a fresh clone

On a Linux host with Docker Engine, Docker Compose v2, Python 3, and Git installed, clone this repository using an SSH key authorized for your GitHub account or this repository. The current Compose file expects host UID/GID 1000 and available ports 8088, 8043, and 1433. The host account must have access to Docker.

```bash
git clone git@github.com:nmiller120/ignition-jmv2.git Ignition
cd Ignition
chmod +x setup.sh
./setup.sh
```

Review `.env` before running. The script uses Docker Compose's environment parser, starts SQL Server, creates `IgnitionDev` and the `ignition` login when absent, grants that login `db_owner` in `IgnitionDev`, and verifies its password. It seeds missing Ignition runtime files, writes the database password from `DB_PASSWORD` to the runtime secret file, and configures the `DockerSecrets` provider and `IgnitionDev` connection. It then waits for Ignition to be healthy and verifies a database session from the gateway. First startup can take several minutes.

You can rerun `./setup.sh`. Existing databases are retained, and existing login passwords are checked rather than reset. The script stops and starts Ignition when applying its connection configuration, so run it when a short interruption is acceptable. An error exits with a nonzero status; inspect `docker compose ps` and service logs before retrying. Normal daily startup remains `docker compose up -d`.

`IGNITION_ADMIN_PASSWORD` initializes a new gateway admin account; editing it does not reset an existing account. `MSSQL_SA_PASSWORD` must match an existing SQL volume. `DB_PASSWORD` must match an existing `ignition` login. Shell environment overrides follow normal Compose precedence.

This reconstructs the base database, login, connection, and committed Ignition configuration/projects. Application tables and rows require SQL migration scripts or a database backup. Excluded gateway users, certificates, and runtime settings require gateway backups or separate configuration. GitHub access must be configured separately on each machine; setup.sh does not create GitHub accounts or SSH keys. Commit and push `setup.sh`, `.env`, and the updated guides manually before rebuilding from a clone. Git SSH credentials are specific to each machine and are not included in the clone.
