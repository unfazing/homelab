# Paseo role

Run `task apps:paseo:deploy` after Terraform attaches `homelab-paseo` and the
guest remounts it. The role installs a checksum-pinned Node runtime and
lockfile-pinned Paseo, Codex, Claude Code and OpenCode. systemd runs Paseo as
the dedicated `paseo` user. The application state and provider credentials live
in the service home under `/srv/homelab/paseo`. Workspaces and per-job worktrees
occupy a separate subdirectory on that dataset.

Reconcile Caddy production and AdGuard to serve
`https://paseo.home.<domain>` over LAN or WireGuard. The guest firewall
admits Caddy to TCP 6767. Paseo requires its own password.
`task apps:paseo:credentials` displays the bootstrap password locally.

Run `task apps:paseo:login PROVIDER=codex`, `PROVIDER=claude`, or
`PROVIDER=opencode` for the respective interactive login. OpenCode requires a
chosen model provider. The operator completes the browser or device sign-in.

For Antigravity, run `task apps:paseo:login PROVIDER=antigravity` and complete
the official Google sign-in from your browser. The pinned `agy` launcher uses
file-based token storage in the Paseo account. Select Antigravity in Paseo and
use Default mode to review tool requests during the pilot.

Run `task apps:paseo:antigravity:remote` to start a Google Remote Control
session in the dedicated pilot directory. Open the CLI's link on the iPhone
with the same Google account. The control session ends when the terminal
process exits.

After Google sign-in, run `task apps:paseo:antigravity:remote:deploy` to
register an always-on device. Select `lab-agents-01` under Devices in
Antigravity Mobile using the same Google account. The vendor's systemd user
service starts at boot after the Paseo data mount. To unregister the VM
from Google Remote Control, run on the VM:

```sh
sudo -u paseo -H env XDG_RUNTIME_DIR="/run/user/$(id -u paseo)" \
  /usr/local/bin/agy remote-control stop
```

For Shared Browser, connect directly in the native Paseo app using the private
hostname, port 443 and TLS. Install a mobile release at least 0.20.0. Open a
Git workspace and use the Shared Browser button. Choose **Take control** for manual
input, then **Release** so the agent can continue. The plugin runs with the
Paseo account's authority and keeps a separate Chromium profile per workspace.
The installed Chromium is checksum-pinned and root-owned. Its AppArmor profile
permits browser sandbox namespaces for that specific executable.
