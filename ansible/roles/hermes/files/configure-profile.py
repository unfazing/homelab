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
    def section_map(name):
        managed = config.get(name)
        if managed is None:
            managed = config[name] = {}
        if not isinstance(managed, dict):
            raise ValueError(f'{name} configuration must be a mapping')
        return managed

    if section == 'screen':
        browser = section_map('browser')
        old_cdp = browser.get('cdp_url') == settings['old_cdp']
        if old_cdp:
            del browser['cdp_url']
        changed = old_cdp
        if home.name == settings['headed_profile']:
            if browser.get('cdp_url'):
                raise ValueError('The screen pilot has a different external CDP endpoint')
            desktop = section_map('bot_desktop')
            desired = {'placement': 'gateway', 'auto_start': False}
            changed = changed or browser.get('headed') is not True or any(
                desktop.get(key) != value for key, value in desired.items()
            )
            desktop.update(desired)
            browser['headed'] = True
    else:
        managed = section_map(section)
        changed = any(managed.get(key) != value for key, value in settings.items())
        managed.update(settings)
    if not changed:
        return False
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
    if section not in {'browser', 'webapp', 'screen'}:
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
