#!/usr/bin/env python3
"""Converge a bootstrapped static guest's gateway/DNS without bouncing its NIC."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def desired_config(current, address, gateway, resolvers):
    result = copy.deepcopy(current)
    interfaces = result['network']['ethernets']
    matches = [name for name, cfg in interfaces.items() if address in cfg.get('addresses', [])]
    if len(matches) != 1:
        raise ValueError('Expected exactly one interface with the existing static address')
    name = matches[0]
    adapter = interfaces[name]
    adapter.pop('gateway4', None)
    adapter['routes'] = [r for r in adapter.get('routes', []) if r.get('to') not in ('default', '0.0.0.0/0')]
    adapter['routes'].append({'to': 'default', 'via': gateway})
    adapter.setdefault('nameservers', {})['addresses'] = resolvers
    return result, name


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def main():
    import yaml  # Provided by the already-bootstrapped cloud-init guest.

    settings = json.load(sys.stdin)
    path = Path('/etc/netplan/50-cloud-init.yaml')
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected the regular bootstrapped Netplan configuration')
    original = path.read_text()
    current = yaml.safe_load(original)
    desired, interface = desired_config(current, settings['address'], settings['gateway'], settings['dns'])
    changed = current != desired
    if changed:
        rendered = yaml.safe_dump(desired, sort_keys=False)
        # Validate alongside all existing overlays, including dedicated Caddy IPs.
        with tempfile.TemporaryDirectory(prefix='homelab-netplan-') as stage:
            directory = Path(stage) / 'etc/netplan'
            shutil.copytree('/etc/netplan', directory)
            candidate = directory / path.name
            candidate.write_text(rendered)
            candidate.chmod(0o600)
            run('netplan', 'generate', '--root-dir', stage)
        backup = path.with_name(path.name + '.before-homelab')
        if not backup.exists():
            backup.write_text(original)
            backup.chmod(0o600)
        descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix='.homelab-network-')
        try:
            with os.fdopen(descriptor, 'w') as stream:
                stream.write(rendered)
            os.chmod(temporary, 0o600)
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)
        run('netplan', 'generate')
    routes = json.loads(run('ip', '-j', '-4', 'route', 'show', 'default'))
    defaults = [r for r in routes if r.get('dev') == interface]
    if len(defaults) != 1 or defaults[0].get('gateway') != settings['gateway']:
        run('ip', 'route', 'replace', 'default', 'via', settings['gateway'], 'dev', interface)
        changed = True
    dns = run('resolvectl', 'dns', interface).split(':', 1)[1].split()
    if dns != settings['dns']:
        run('resolvectl', 'dns', interface, *settings['dns'])
        changed = True
    print(json.dumps({'changed': changed, 'interface': interface, 'gateway': settings['gateway']}))


if __name__ == '__main__':
    main()
