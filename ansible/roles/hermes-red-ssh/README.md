# Hermes SSH to red

The operator explicitly approved `server@192.168.1.9`, including its existing
Docker-group/root-equivalent host authority (D-091). This is not a sandbox or
restricted app deployment account; red's data, services and credentials are within
its effective authority. No sudo policy or existing account membership is changed.

Run `task apps:hermes:red-ssh:deploy`. It requires the existing Hermes container,
durable dataset and trusted controller SSH access to agents and red. No red sudo
password is needed: enrollment edits only server's own authorized_keys. It does
not create accounts, containers, repositories or one-time migration fixtures.

- New private key: `/srv/homelab/hermes/.ssh/id_ed25519_red` on the guest,
  `/opt/data/.ssh/id_ed25519_red` in Hermes; UID/GID 10000, mode 0600. It is separate
  from the existing Gitea key and never leaves the agents dataset.
- `red-server` alias uses `server`, port 22, BatchMode, IdentitiesOnly and strict
  host-key verification against `.ssh/red_known_hosts`. The public host key is
  obtained over the controller's already-verified SSH connection, not TOFU scanning.
- `.ssh/config.d/red-server.conf` is included without replacing Gitea's alias or
  other existing config. The canonical hermes-git template preserves this include.
- Red's one managed authorized_keys line is `restrict,pty,from="192.168.1.102"`.
  Normal command execution/PTY is allowed; forwarding/user rc are disabled for
  this login. These options do not contain a user who can administer red through
  Docker or edit its own account policy after login. Existing operator keys remain.
- Agent egress admits only `.9:22` plus the pre-existing `.9:3000` exception.
  Proxmox/router management and all other direct red ports remain denied. SSH can
  still run commands with red's own network authority; this is not a proxy firewall.
- A discoverable `homelab-red-ssh` Hermes skill documents the alias and authority.

Inside the agent: `ssh red-server 'hostname; id; docker ps'`.
Verification uses UID 10000 inside the real Hermes container, checks authentication,
server/Docker membership and Docker API access, and retains other network denials.
Tests cover independent key persistence, strict host pinning, config preservation
and refusing linked SSH state. Reapply the deployment for repeat convergence.

To revoke, remove the `hermes-red@lab-agents-01` authorized_keys line and the port-22
exception from the canonical policy, then deploy that policy. Removing a local key
alone does not revoke copies. Do not delete the separate Gitea identity.
