# Ansible configuration

Ansible configures the Proxmox host and the guests created by Terraform. VM lifecycle remains in Terraform; generic image construction remains in Packer.

## Layout

- `playbooks/common.yml` is the safe first convergence boundary and applies no workload configuration.
- `playbooks/site.yml` imports the common baseline, then composes approved workload roles.
- `roles/common` applies shared guest configuration.
- `roles/persistent-data` mounts only the VirtioFS tags assigned by Terraform; application roles own dataset permissions.
- `roles/docker-engine` installs reviewed Docker CE and Compose versions from Docker's official repository without granting the administrator user root-equivalent Docker-group access.
- `roles/wg-easy` installs a pinned, isolated Compose service with native per-client filtering and identity-free fail-closed guards. Empty state gets a server/admin and no clients; existing clients/allowlists remain runtime data. No legacy export is required. Historical migration helpers live under `history/`; router cutover stays separate.
- `roles/cloudflare-ddns` maintains the apex and `vpn` DNS-only A records through a hardened systemd timer on `lab-access-01`.
- `roles/caddy` builds the pinned Cloudflare-enabled Caddy image and terminates private HTTPS on `lab-services-01` without mounting the Docker socket.
- `roles/adguard` will configure an AdGuard Compose project on `lab-access-01` after its deployment contract is approved.
- `roles/gitea` deploys the pinned Gitea Compose project on `lab-services-01`; Nextcloud and password-manager remain placeholders.
- `roles/hermes` is a Compose placeholder for `lab-agents-01`.
- `inventories/homelab/hosts.example.yml` documents the expected generated inventory shape and is used for syntax validation.
- `inventories/homelab/group_vars/access.yml.example` documents non-secret access-service variables beside the inventory that consumes them.

## Inventory contract

Terraform exposes the `ansible_inventory` output. `task config:inventory` converts it into ignored `.generated/ansible/hosts.json`; committed inventory files are examples only. The generated file contains addresses, groups, SSH user, port, assigned VirtioFS tags and mount points, and the generic image's stable `/usr/bin/python3` interpreter path—not credentials.

Use the generated inventory through Task:

```sh
task config:inventory
task config:validate
task config:ping
task config:common-check
task config:common
task apps:ddns:check
task apps:ddns:deploy
task apps:caddy:check
task apps:caddy:deploy-staging
task apps:caddy:deploy-production
task apps:gitea:check
task apps:gitea:deploy
task apps:gitea:credentials
```

`config:common` invokes only `playbooks/common.yml`. It does not install WireGuard, Docker, or applications. SSH host-key checking is enabled; trust a changed guest key explicitly before convergence.

`apps:ddns:deploy` reads `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_DDNS_API_TOKEN` from the controller environment. It never passes the token on the command line or writes it to generated repository files. The token must be restricted to one zone with Zone Read and DNS Edit permissions.

## Current limitations

- Router, switch, and Proxmox host roles are not implemented.
- WireGuard peer configuration is still generated on `lab-access-01`; encrypted controller-side secret management remains open.
- AdGuard, Nextcloud, Vaultwarden, and Hermes remain excluded from `site.yml` until their pinned images, ports, data mounts, and secret handling are approved. Gitea uses its dedicated playbook and Task commands.
- The shared services VM is one trust and failure boundary; each application still requires a separate Compose project, network, secrets, and ZFS-backed dataset.
- The example access variables are documentation, not deployable secrets.

## Guest routing

Guest routing follows `terraform/deployment.tfvars.json`. `task config:network`
updates existing static VM Netplan and live gateway/DNS, plus blue's bridge
gateway and resolver, without restarting NICs, VMs or Docker. The guest role is
also included before common package operations. Candidate Netplan is validated
with all existing overlays, preserving secondary Caddy addresses and unrelated
routes; original guest configuration is backed up once. Established SSH host
keys are retained on later cloud-init runs. The management inventory is used
only by this explicit Task, never by guest baselines. Red remains DHCP and its
router reservation is managed by the operator; this Task does not renew its lease.

OpenWrt is `192.168.1.1`, DHCP `.20–.99`; `.10` and `.100–.105` stay excluded.
VM hosts use router DNS; private-name forwarding from OpenWrt to AdGuard is
deferred. LAN clients and VPN profiles that use AdGuard `.100` still resolve
private names. Restoring VM routing permits the existing DDNS timer to update
the public endpoint; it does not configure the router's WAN port forward.

## VM administrator SSH keys

`terraform/keys/keys.pub` lists the approved Ed25519 public keys, one per line.
Terraform's VM module parses the list for cloud-init bootstrap of future clones.
For running VMs, use `task config:ssh-keys`: it generates the Terraform VM inventory
and runs only `roles/vm-admin-ssh` against each VM's existing administrator (`user`).
The common baseline also includes this role for hosts marked `homelab_managed_vm`.
Physical red and Proxmox are outside this enrollment.

The role validates each key with OpenSSH, appends missing identities and preserves
existing entries, comments and restrictions. It does not create accounts, restart
SSH/applications, reboot VMs or run Terraform apply. File permissions stay 0700 for
`.ssh` and 0600 for `authorized_keys`. A second run should report no changes.

For another device, add only its public key to the shared file and rerun the Task.
Do not supply a private key. Removing a line does not revoke a key already present
on a VM; perform revocation explicitly. If Terraform's `ssh_public_key_file` is
overridden, set Ansible's `vm_admin_ssh_public_key_file` to the same controller file.
