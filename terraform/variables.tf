variable "pm_api_url" {
  type        = string
  description = "URL to access the Proxmox API. Usually <domain/ip-addr>:8006/api2/json."
}

variable "pm_api_token_id" {
  type        = string
  description = "Name of Proxmox Access Token with permissions for terraform provider."
}

variable "pm_api_token_secret" {
  type        = string
  description = "Proxmox Access Token secret."
  sensitive   = true
}

variable "ssh_public_key_file" {
  type        = string
  description = "Path to approved administrator SSH public keys, one per line, shared with Ansible live enrollment."
  default     = "./keys/keys.pub"
}

variable "debug_password" {
  type        = string
  description = "Optional temporary password for the cloud-init user during debugging."
  default     = null
  sensitive   = true
}

variable "cloud_init_user" {
  type        = string
  description = "Administrative user created by cloud-init in deployed VMs."
  default     = "user"
}

variable "dns_servers" {
  type        = list(string)
  description = "Guest host resolvers, shared with live Ansible network convergence."
  default     = []
}

variable "vms" {
  description = "VM definitions keyed by deployed VM name."
  type = map(object({
    vmid              = number
    target_node       = string
    clone_id          = number
    cpu_cores         = optional(number, 2)
    memory_mb         = optional(number, 4096)
    disk_gb           = optional(number, 100)
    disk_storage      = optional(string, "local-lvm")
    bridge            = optional(string, "vmbr0")
    vlan_tag          = optional(number)
    ipv4_address      = optional(string, "dhcp")
    ipv4_gateway      = optional(string)
    mac_address       = optional(string)
    ansible_host      = optional(string)
    ansible_groups    = optional(set(string), [])
    virtiofs_mappings = optional(map(string), {})
  }))
}
