#!/usr/bin/env python3
"""Create the ignored controller-side browser desktop credential."""

import json
import os
import secrets
import stat
from pathlib import Path


def main() -> None:
    directory = Path('.generated/secrets')
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / 'hermes-browser.json'
    if path.exists() or path.is_symlink():
        if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) != 0o600:
            raise SystemExit('Hermes browser secret must be a regular mode-0600 file')
        existing = json.loads(path.read_text(encoding='utf-8'))
        if not all(existing.get(key) for key in ('username', 'password')):
            raise SystemExit('Hermes browser secret is incomplete; inspect it before retrying')
        return

    # A leading dash is ambiguous to the image's openssl password-hash command.
    material = {'username': 'browser', 'password': 'b' + secrets.token_urlsafe(24)}
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        json.dump(material, stream)
        stream.write('\n')


if __name__ == '__main__':
    main()
