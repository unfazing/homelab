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

For Shared Browser, connect directly in the native Paseo app using the private
hostname, port 443 and TLS. Install a mobile release at least 0.20.0. Open a
Git workspace and use the Shared Browser button. Choose **Take control** for manual
input, then **Release** so the agent can continue. The plugin runs with the
Paseo account's authority and keeps a separate Chromium profile per workspace.
The installed Chromium is checksum-pinned and root-owned. Its AppArmor profile
permits browser sandbox namespaces for that specific executable.
