"""Prepare bind mounts without host Python, Bash, or access to the Docker socket."""
import json
import os
from pathlib import Path
import shutil
import uuid

root = Path('/target')
data = root / 'data'
core = root / 'core/ignition'
password = os.environ['DB_PASSWORD']
if not password or '\n' in password or '\r' in password or len(password) > 128:
    raise SystemExit('DB_PASSWORD must be a nonempty single line of at most 128 characters.')
uid = int(os.environ.get('IGNITION_UID', '1000'))
gid = int(os.environ.get('IGNITION_GID', '1000'))

def mkdir(path):
    if not path.exists():
        mkdir(path.parent)
        path.mkdir()
        os.chown(path, uid, gid)

def write_missing(path, content, mode=0o644):
    mkdir(path.parent)
    if path.exists():
        return
    temp = path.with_name(path.name + '.init-tmp')
    temp.write_bytes(content)
    temp.chmod(mode)
    os.chown(temp, uid, gid)
    temp.replace(path)

def resource(path, config):
    write_missing(path / 'config.json', (json.dumps(config, indent=2) + '\n').encode())
    metadata = {'scope': 'A', 'version': 1, 'restricted': False,
                'overridable': True, 'files': ['config.json'],
                'attributes': {'enabled': True, 'uuid': str(uuid.uuid4())}}
    write_missing(path / 'resource.json', (json.dumps(metadata, indent=2) + '\n').encode())

secret = data / 'secrets/database-password'
if secret.exists() and secret.read_bytes() != password.encode():
    raise SystemExit('Runtime database secret differs from DB_PASSWORD. Stop Ignition and synchronize the existing login and secret before retrying.')

# Never overwrite gateway configuration on subsequent compose up invocations.
provider_path = core / 'secret-provider/DockerSecrets'
provider = {'profile': {'type': 'file'}, 'settings': {'files': {'DatabasePassword': {
    'description': '', 'filePath': '/usr/local/bin/ignition/data/secrets/database-password',
    'fileType': 'CLEARTEXT'}}}}
connection_path = core / 'database-connection/IgnitionDev'
connection = {'driver': 'Microsoft SQLServer', 'translator': 'MSSQL', 'username': 'ignition',
    'connectURL': 'jdbc:sqlserver://sqlserver:1433',
    'connectionProps': 'databaseName=IgnitionDev;encrypt=true;trustServerCertificate=true',
    'password': {'type': 'Referenced', 'data': {'providerName': 'DockerSecrets', 'secretName': 'DatabasePassword'}},
    'validationQuery': 'SELECT 1', 'testOnBorrow': True}
for path, expected in [(provider_path, provider), (connection_path, connection)]:
    existing = path / 'config.json'
    if existing.exists():
        actual = json.loads(existing.read_text())
        # Additional pool settings, etc. are preserved.
        for key in expected:
            if key not in actual or actual[key] != expected[key]:
                raise SystemExit(f'{existing}: existing {key} differs from the expected bootstrap configuration; review it with the gateway stopped.')

# A partially populated mount bypasses Ignition's automatic image-data seeding.
# Seed only on a fresh/partial installation, leaving existing runtime data intact.
if not (data / '.compose-seeded').exists() and not (data / 'gateway.xml').exists():
    for src in sorted(Path('/seed').rglob('*')):
        dest = data / src.relative_to('/seed')
        if src.is_dir():
            mkdir(dest)
        elif not dest.exists():
            mkdir(dest.parent)
            shutil.copyfile(src, dest)
            os.chown(dest, uid, gid)
    write_missing(data / '.compose-seeded', b'8.3.9\n')
write_missing(secret, password.encode(), 0o600)
resource(provider_path, provider)
resource(connection_path, connection)
print('Ignition runtime files and database connection prepared.', flush=True)
