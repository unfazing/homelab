#!/usr/bin/env python3
"""Merge managed Webapp or CDP settings without replacing other profile settings."""

import io
import json
import os
import sys
import tempfile
from pathlib import Path


def configure(home: Path, section: str, settings: dict) -> bool:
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
    managed = config.get(section)
    if managed is None:
        managed = config[section] = {}
    if not isinstance(managed, dict):
        raise ValueError(f'{section} configuration must be a mapping')
    if all(managed.get(key) == value for key, value in settings.items()):
        return False
    managed.update(settings)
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
    section, raw_settings, *profiles = sys.argv[1:]
    if section not in {'browser', 'webapp'}:
        raise ValueError('invalid managed config section')
    settings = json.loads(raw_settings)
    changed = []
    for profile in profiles:
        if profile != 'default' and (not profile.replace('-', '').replace('_', '').isalnum()):
            raise ValueError('invalid profile name')
        home = Path('/opt/data') if profile == 'default' else Path('/opt/data/profiles') / profile
        if configure(home, section, settings):
            changed.append(profile)
    print(json.dumps({'changed_profiles': changed}))
