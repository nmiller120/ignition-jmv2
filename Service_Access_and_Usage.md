# Service Access and Daily Operations

HM SVR 02  |  November 13 2026

Use this guide to connect from Windows, develop in Ignition and SQL Server, and commit changes manually to Gitea. Commands identify their intended machine. Consult passwords.txt for the saved service passwords and the [Environment Setup reference](Environment_Setup.md) for storage details.

## Connect to Linux from Windows PowerShell

```text
ssh -i "$env:USERPROFILE\.ssh\ignition_deploy_v2" nmiller42@hm-svr-02
```

This is the verified passwordless SSH key on Nick's workstation. Port 22 is the Linux login port. The Linux account password remains user-managed and is not included in the package. Type exit to return to Windows PowerShell. Other developers should use their own SSH keys and accounts.

## Log in to Ignition

Open http://hm-svr-02:8088 in a browser and log in as admin using passwords.txt. Use Launch Designer, or install the Designer Launcher from the gateway. Add this gateway in the launcher and open or create your development project. Save Designer changes before reviewing them with Git.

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

## Log in to Gitea

Open http://hm-svr-02:3000 and log in as nmiller42 with the password in passwords.txt. The repository is http://hm-svr-02:3000/nmiller42/Ignition. The account was created with the placeholder email nmiller42@hm-svr-02.local. Replace it with your preferred email in account settings. The administrator can create an account for the second developer and grant repository access.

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

After upstream tracking is established, use git push. Refresh the repository in Gitea to see the commit and file differences. A successful commit saves history locally. A successful push sends that history to Gitea.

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
cd /home/nmiller42/docker/Gitea
docker compose ps
docker compose logs --tail 100 gitea
docker compose up -d
```

docker compose down stops and removes that stack's containers while retaining its persistent data. docker compose up -d recreates the containers. Adding -v to down deletes named volumes and would remove SQL Server data. Container restart and recreation can interrupt active sessions.

## Common checks

Git permission denied. Run git remote -v and git config --get core.sshCommand from the Ignition directory. The configured deployment key is on the Linux server. Nick's Windows SSH key is used to log into Linux.

Push rejected because the remote advanced. Use git fetch origin and inspect the changes. Resolve the divergence before pushing. Coordinate any merge or branch checkout that changes files used by the live gateway.

Changes pulled into gateway files. Ignition may require Scan File System in Platform > System > Projects for projects and Platform > System > Modes for configuration. Branch changes can affect the running development gateway.

Database connection faulted. Check SQL Server container health and Ignition's connection details. The gateway uses sqlserver:1433 internally. SSMS uses hm-svr-02,1433 externally.

Slow startup. Check docker compose logs and free -h. Container recreation may spend time updating file ownership. The host has limited RAM and uses swap.

Password mismatch. passwords.txt contains saved provisioning values. A later password change may require updating the corresponding application configuration and this private record.

## Backup scope

Keep off-machine copies of gateway backups and private gateway files, SQL Server backups, and Gitea configuration and data. Use service-aware backups or stop the relevant service before a filesystem copy. A live copy of database files may be inconsistent. Git history covers committed files and does not capture SQL database rows, all gateway state, or uncommitted work.
