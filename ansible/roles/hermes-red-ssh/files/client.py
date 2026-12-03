#!/usr/bin/python3
"""Run as UID 10000: generate an independent key and preserve existing SSH config."""
import json
from pathlib import Path
import re
import subprocess
import sys


def write_if_changed(path, text, mode=0o600):
    if path.is_symlink():
        raise ValueError('Refusing linked SSH configuration')
    changed = not path.exists() or path.read_text() != text
    if changed:
        path.write_text(text)
    if path.stat().st_mode & 0o777 != mode:
        changed = True
    path.chmod(mode)
    return changed


def prepare(home, config):
    assert config['address'] == '192.168.1.9' and config['user'] == 'server'
    hostkey = config['host_key'].split()
    assert len(hostkey) >= 2 and hostkey[0] == 'ssh-ed25519' and re.fullmatch(r'[A-Za-z0-9+/=]+', hostkey[1])
    ssh = home / '.ssh'
    if ssh.is_symlink():
        raise ValueError('Refusing linked SSH directory')
    ssh.mkdir(mode=0o700, exist_ok=True)
    key = ssh / 'id_ed25519_red'
    if key.is_symlink() or key.with_suffix('.pub').is_symlink():
        raise ValueError('Refusing linked key material')
    changed = False
    if not key.exists():
        subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-C','hermes-red@lab-agents-01','-f',str(key)],check=True,capture_output=True)
        changed = True
    if key.stat().st_mode & 0o777 != 0o600:
        key.chmod(0o600)
        changed = True
    public = subprocess.check_output(['ssh-keygen','-y','-f',str(key)],text=True).strip() + ' hermes-red@lab-agents-01'
    changed |= write_if_changed(key.with_suffix('.pub'), public+'\n', 0o644)
    directory = ssh / 'config.d'
    if directory.is_symlink():
        raise ValueError('Refusing linked configuration include directory')
    directory.mkdir(mode=0o700, exist_ok=True)
    changed |= write_if_changed(ssh/'red_known_hosts',config['address']+' '+hostkey[0]+' '+hostkey[1]+'\n')
    alias='''Host red-server
  HostName 192.168.1.9
  User server
  Port 22
  IdentityFile /opt/data/.ssh/id_ed25519_red
  IdentitiesOnly yes
  UserKnownHostsFile /opt/data/.ssh/red_known_hosts
  StrictHostKeyChecking yes
  UpdateHostKeys no
  BatchMode yes
  ConnectTimeout 8
'''
    changed |= write_if_changed(directory/'red-server.conf',alias)
    config_file = ssh/'config'
    include = 'Include /opt/data/.ssh/config.d/*.conf'
    if config_file.is_symlink():
        raise ValueError('Refusing linked SSH client config')
    old=config_file.read_text() if config_file.exists() else ''
    if include not in old.splitlines():
        changed |= write_if_changed(config_file,include+'\n'+old)
    return {'changed':changed,'public_key':public}


if __name__ == '__main__':
    try:
        print(json.dumps(prepare(Path(sys.argv[1]),json.load(sys.stdin))))
    except Exception:
        raise SystemExit('Agent red SSH preparation failed; no private key values displayed.')
