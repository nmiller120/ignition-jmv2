#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
exec python3 - <<'PY'
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

root = Path.cwd()
lock = open(Path(tempfile.gettempdir()) / ('ignition-setup-' + hashlib.sha256(str(root).encode()).hexdigest()[:16] + '.lock'), 'w')
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit('Another setup is running for this directory.')

def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def capture(args):
    return subprocess.check_output(args, text=True).strip()

def compose(*args):
    return ['docker', 'compose', *args]

def wait_healthy(service):
    deadline = time.monotonic() + 900
    print('Waiting for ' + service + ' readiness...', flush=True)
    while time.monotonic() < deadline:
        cid = capture(compose('ps', '-q', service))
        if cid:
            state = json.loads(capture(['docker', 'inspect', cid]))[0]['State']
            if state.get('Health', {}).get('Status') == 'healthy':
                return cid
            if state['Status'] in ('exited', 'dead'):
                raise RuntimeError(service + ' exited. Inspect docker compose logs ' + service)
        time.sleep(5)
    raise RuntimeError(service + ' did not become healthy within 15 minutes.')

def atomic_write(path, content, mode=0o644):
    if path.exists() and path.read_bytes() == content:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.setup-tmp')
    temporary.write_bytes(content)
    temporary.chmod(mode)
    temporary.replace(path)
    return True

def resource(path, config):
    changed = False
    target = path / 'config.json'
    if not target.exists() or json.loads(target.read_text()) != config:
        changed = atomic_write(target, (json.dumps(config, indent=2) + '\n').encode())
    metadata = path / 'resource.json'
    if not metadata.exists():
        value = {'scope':'A','version':1,'restricted':False,'overridable':True,
                 'files':['config.json'],'attributes':{'enabled':True,'uuid':str(uuid.uuid4())}}
        atomic_write(metadata, (json.dumps(value, indent=2) + '\n').encode())
        changed = True
    return changed

if not (root / '.env').is_file():
    sys.exit('Create .env with IGNITION_ADMIN_PASSWORD, MSSQL_SA_PASSWORD, and DB_PASSWORD.')
configuration = json.loads(capture(compose('config', '--format', 'json')))
environment = dict(line.split('=', 1) for line in capture(compose('config', '--environment')).splitlines() if '=' in line)
for key in ['IGNITION_ADMIN_PASSWORD','MSSQL_SA_PASSWORD','DB_PASSWORD']:
    if not environment.get(key):
        sys.exit('Missing required value in .env: ' + key)
password = environment['DB_PASSWORD']
if '\n' in password or '\r' in password or len(password) > 128:
    sys.exit('DB_PASSWORD must be a single line of at most 128 characters.')
sa_password = configuration['services']['sqlserver']['environment']['MSSQL_SA_PASSWORD']

def sql(query, username='sa', database='master', secret=None):
    # Send SQL through stdin and credentials through the process environment.
    env = os.environ.copy()
    env['SQLCMDPASSWORD'] = secret if secret is not None else sa_password
    result = subprocess.run(compose('exec','-T','-e','SQLCMDPASSWORD','sqlserver',
        '/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U',username,'-d',database,
        '-C','-b','-W','-h','-1'), input=query, text=True, capture_output=True, env=env)
    if result.returncode:
        # SQL errors may echo statements containing credentials.
        details = (result.stdout + result.stderr).replace(sa_password, '[redacted]').replace(password, '[redacted]').replace(password.replace(chr(39), chr(39)*2), '[redacted]')
        raise RuntimeError('SQL operation failed: ' + details)
    return result.stdout.strip()

print('Starting SQL Server...', flush=True)
run(compose('up','-d','sqlserver'))
wait_healthy('sqlserver')
# SQL can pass SELECT 1 while an existing application database is still recovering.
deadline = time.monotonic() + 300
while True:
    try:
        sql("IF DB_ID(N'IgnitionDev') IS NOT NULL EXEC(N'USE [IgnitionDev]; SELECT 1;');\nGO\n")
        break
    except RuntimeError as error:
        if not any(code in str(error) for code in ['Msg 904,', 'Msg 927,']) or time.monotonic() >= deadline:
            raise
        time.sleep(5)
escaped = password.replace("'", "''")
sql("SET NOCOUNT ON; IF DB_ID(N'IgnitionDev') IS NULL CREATE DATABASE [IgnitionDev];\nGO\n"
    "IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name=N'ignition') "
    "CREATE LOGIN [ignition] WITH PASSWORD=N'" + escaped + "', CHECK_POLICY=ON;\nGO\n"
    "USE [IgnitionDev]; IF USER_ID(N'ignition') IS NULL CREATE USER [ignition] FOR LOGIN [ignition]; "
    "IF IS_ROLEMEMBER(N'db_owner', N'ignition') <> 1 ALTER ROLE [db_owner] ADD MEMBER [ignition];\nGO\n")
sql('SET NOCOUNT ON; SELECT 1;\nGO\n', 'ignition', 'IgnitionDev', password)
print('Database and application login verified.', flush=True)

data = root / 'ignition/data'
data.mkdir(parents=True, exist_ok=True)
if not (data / 'gateway.xml_clean').exists():
    # Copy only missing image defaults. A retry preserves files already copied.
    print('Seeding Ignition base data...', flush=True)
    image = configuration['services']['ignition']['image']
    run(['docker','run','--rm','--user',str(os.getuid())+':'+str(os.getgid()),
         '--entrypoint','sh','-v',str(data)+':/seed',image,
         '-c','cp -a -n /usr/local/bin/ignition/data/. /seed/'])
(root / 'ignition/projects').mkdir(parents=True, exist_ok=True)
core = root / 'ignition/config/core/ignition'
connection_path = core / 'database-connection/IgnitionDev'
connection_file = connection_path / 'config.json'
connection = json.loads(connection_file.read_text()) if connection_file.exists() else {}
connection.update({'driver':'Microsoft SQLServer','translator':'MSSQL','username':'ignition',
    'connectURL':'jdbc:sqlserver://sqlserver:1433',
    'connectionProps':'databaseName=IgnitionDev;encrypt=true;trustServerCertificate=true',
    'password':{'type':'Referenced','data':{'providerName':'DockerSecrets','secretName':'DatabasePassword'}},
    'validationQuery':'SELECT 1','testOnBorrow':True})
provider_path = core / 'secret-provider/DockerSecrets'
provider_file = provider_path / 'config.json'
provider = json.loads(provider_file.read_text()) if provider_file.exists() else {'profile':{'type':'file'},'settings':{}}
if provider.get('profile',{}).get('type') != 'file':
    raise RuntimeError('DockerSecrets exists with a different provider type; preserve and inspect it.')
provider.setdefault('settings',{}).setdefault('files',{})['DatabasePassword'] = {
    'description':'','filePath':'/usr/local/bin/ignition/data/secrets/database-password','fileType':'CLEARTEXT'}
running = capture(compose('ps','-q','ignition'))
if running:
    # Stop before modifying resources so the gateway cannot overwrite provisioning.
    run(compose('stop','ignition'))
atomic_write(data / 'secrets/database-password', password.encode(), 0o600)
resource(provider_path, provider)
resource(connection_path, connection)
print('Starting Ignition with its database connection...', flush=True)
run(compose('up','-d','ignition'))
cid = wait_healthy('ignition')
hostname = json.loads(capture(['docker','inspect',cid]))[0]['Config']['Hostname'].replace("'", "''")
deadline = time.monotonic() + 120
while time.monotonic() < deadline:
    count = sql("SET NOCOUNT ON; SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE login_name=N'ignition' AND host_name=N'"+hostname+"';\nGO\n")
    if int(count) > 0:
        print('Setup complete. Ignition is healthy and connected to IgnitionDev.', flush=True)
        break
    time.sleep(5)
else:
    raise RuntimeError('Ignition is healthy but its database session was not verified. Check the gateway connection status.')
PY
