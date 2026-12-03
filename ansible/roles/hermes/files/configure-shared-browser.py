#!/usr/bin/env python3
"""Merge a CDP endpoint into selected existing profiles, preserving other settings."""

import io
import json
import os
import sys
import tempfile
from pathlib import Path


def configure(home: Path, endpoint: str) -> bool:
    path = home / 'config.yaml'
    if not path.is_file():
        return False
    try:
        from ruamel.yaml import YAML
        yaml = YAML()
        config = yaml.load(path.read_text()) or {}
        output = io.StringIO()
        dump = lambda value: yaml.dump(value, output)
    except ImportError:
        import yaml
        config = yaml.safe_load(path.read_text()) or {}
        output = io.StringIO()
        dump = lambda value: yaml.safe_dump(value, output, sort_keys=False)
    browser = config.get('browser')
    if browser is None:
        browser = config['browser'] = {}
    if not isinstance(browser, dict):
        raise ValueError('browser configuration must be a mapping')
    if browser.get('cdp_url') == endpoint:
        return False
    browser['cdp_url'] = endpoint
    dump(config)
    descriptor, temporary = tempfile.mkstemp(dir=home, prefix='.browser-config-')
    try:
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(output.getvalue())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return True


if __name__ == '__main__':
    endpoint, *profiles = sys.argv[1:]
    changed = []
    for profile in profiles:
        if profile != 'default' and (not profile.replace('-', '').replace('_', '').isalnum()):
            raise ValueError('invalid profile name')
        home = Path('/opt/data') if profile == 'default' else Path('/opt/data/profiles') / profile
        if configure(home, endpoint):
            changed.append(profile)
    print(json.dumps({'changed_profiles': changed}))
