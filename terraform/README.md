# Terraform provisioning

Terraform clones the generic Packer image and owns rebuildable VM infrastructure: CPU, memory, OS disks, NICs, VLAN tags, cloud-init identity, and machine-readable outputs. Application configuration remains in Ansible.

The deployment uses `bpg/proxmox` `0.112.0`. The three existing VMs were imported from the former Telmate resource addresses without recreation. The module keeps its clone block for new machines but lifecycle-ignores clone provenance because Proxmox cannot report that create-time information after import.

## Layout

- `main.tf` composes one reusable module instance per entry in `var.vms`.
- `modules/proxmox-vm` owns the Proxmox VM resource.
- `image-verification` uses that module for one linked template-test clone in an isolated local state, then automatically destroys it.
- `outputs.tf` exposes VM identity and the non-secret Ansible inventory contract.
- `deployment.tfvars.json` is the versioned, non-secret three-VM topology. Never add credentials or private keys to it.
- `migrations.tf` records the state-preserving rename from `lab-data-01` to `lab-services-01`.

The image-verification clone receives an explicit DHCP `ipconfig0`. The current F620 DHCP server misaddresses a second clone's Offer at Ethernet layer, so multi-clone verification is deferred until it can use excluded static test addresses or DHCP moves to the target firewall router.

## VM input contract

Each `vms` entry is keyed by its workload-independent hostname. It selects the template, capacity, bridge, VLAN, network configuration, and Ansible groups. For example:

```hcl
vms = {
  lab-access-01 = {
    target_node    = "blue"
    clone_id       = 9000
    cpu_cores      = 1
    memory_mb      = 1536
    disk_gb        = 16
    disk_storage   = "local-lvm"
    bridge         = "vmbr0"
    vlan_tag       = 20
    ipv4_address   = "10.73.20.10/24"
    ipv4_gateway   = "10.73.20.1"
    ansible_host   = "10.73.20.10"
    ansible_groups = ["access"]
  }
}
```

The temporary flat-LAN topology uses fixed VM IDs `1000`–`1002` and addresses `192.168.1.100`–`192.168.1.102`. Before applying it, reduce the F620 DHCP end address to `192.168.1.99`, then export `HOMELAB_STATIC_RANGE_RESERVED=yes`. The final VLAN deployment will replace these temporary addresses with the approved `10.73.0.0/16` plan.

## Flow

```sh
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform plan -var-file=deployment.tfvars.json
terraform -chdir=terraform apply -var-file=deployment.tfvars.json
terraform -chdir=terraform output -json ansible_inventory
```

The equivalent operator commands are `task infra:init`, `task infra:validate`, `task infra:plan`, `task infra:apply`, and `task infra:output`. Apply remains interactive and refuses to start without the static-range confirmation variable.

The final output is consumed by `task config:inventory`, which atomically writes ignored `.generated/ansible/hosts.json`. Continue with [the Ansible guide](/Users/lian/dev/homelab/ansible/README.md) only after Terraform apply and inventory generation succeed.

## Gateway and guest DNS

The canonical topology now uses OpenWrt gateway `192.168.1.1` and explicit host
DNS from `dns_servers` in `deployment.tfvars.json`. Apply updates Proxmox's
cloud-init seed; use `task config:network` to converge existing guest Netplan and
live routing. The common guest baseline also includes that convergence. Seeds
and runtime networking are separate; no VM restart is needed for this routing
repair. `reboot_after_update = false` prevents the provider from automatically
powering off or rebooting guests. Changes requiring offline maintenance fail or
emit a manual-reboot warning; schedule those changes explicitly. Guest SSH host
identity is preserved by Ansible before later seed-driven cloud-init runs.

## Administrator public keys

`keys/keys.pub` contains one approved public key per line. The VM module converts
that file to cloud-init's key list; blank lines and `#` comments are ignored. The
existing singular string input remains compatible with image/storage verification
callers that supply one temporary key.

Cloud-init bootstraps new clones. Updating its seed is not the live guest key-update
mechanism: use `task config:ssh-keys` to add keys to existing VMs with Ansible and no
reboot, service restart or Terraform apply. Both paths default to this same file.
