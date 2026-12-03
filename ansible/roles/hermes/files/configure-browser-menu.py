#!/usr/bin/env python3
"""Keep Chromium's menu launcher on the same profile/CDP path as autostart."""

import json
import os
import stat
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

NAMESPACE = 'http://openbox.org/3.4/menu'
COMMAND = '/bin/sh /config/.config/labwc/autostart'
ET.register_namespace('', NAMESPACE)


def configure(path: Path) -> bool:
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected a regular browser menu file')
    tree = ET.parse(path)
    commands = tree.findall('.//m:item[@label="Chromium"]/m:action[@name="Execute"]/m:command', {'m': NAMESPACE})
    if len(commands) != 1:
        raise ValueError('Expected exactly one Chromium launcher')
    if commands[0].text == COMMAND:
        return False
    commands[0].text = COMMAND
    mode = stat.S_IMODE(path.stat().st_mode)
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix='.browser-menu-')
    try:
        with os.fdopen(descriptor, 'wb') as output:
            tree.write(output, encoding='utf-8', xml_declaration=True)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return True


if __name__ == '__main__':
    directory = Path('/config/.config/labwc')
    changed = [name for name in ('menu.xml', 'menu.xml.bak') if configure(directory / name)]
    if changed:
        # Reload window-manager configuration without closing any application.
        subprocess.run(['pkill', '-HUP', '-u', str(os.getuid()), '-x', 'labwc'], check=True)
    print(json.dumps({'changed': bool(changed)}))
