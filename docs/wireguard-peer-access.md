# WireGuard per-client access

Current service: wg-easy 15.5.0 on `lab-access-01` (`192.168.1.100`).
Use the VPN endpoint that reaches wg-easy on `.100`. The
[legacy host procedure](../history/2026-10-27-wireguard-migration/legacy-peer-access.md)
applies only to the old VPN on `.9`.

## Native firewall and ownership

In **Admin Panel → Interface → Traffic Filtering**, **Enable Per-Client
Firewall** is enabled. Ansible ensures this service-wide setting; each client's
identity, routes and **Firewall Allowed IPs** are runtime settings managed in
wg-easy. Fresh installs create no clients and need no old export files.

The feature is experimental in the pinned upstream release. Its allowlist is
server-enforced for forwarded traffic. A generic container guard blocks tunnel
INPUT to container-local services and drops forwarding when the native chain is
missing, disabled or being rebuilt. Established LAN responses can return.
These guards are independent of client names, addresses and keys.

**Important:** an empty Firewall Allowed IPs list falls back to client Allowed
IPs, then the default routes. A full-tunnel client with an empty firewall list
therefore has broad access. Set an explicit list for every restricted client.
Disabling native filtering makes tunnel forwarding fail closed in this deployment.

## Gareth: Inkling, Gitea web and DNS

1. Open [the dashboard](https://wireguard.home.donk.live), sign in as `admin`,
   and confirm the global firewall toggle above is enabled.
2. Edit **gareth**; confirm its tunnel address is `10.115.145.7`.
3. Under **Firewall Allowed IPs**, use these four entries:

```text
192.168.1.104:443/tcp
192.168.1.105:443/tcp
192.168.1.100:53/tcp
192.168.1.100:53/udp
```

Replace the previous `.9:3000/tcp` grant. Everything else forwarded from that
peer is blocked, including direct access to red, Git SSH, shared Caddy `.101:443`
and internet egress. Use port-specific entries to avoid allowing every port.

Keep the separate **Allowed IPs** routing field as:

```text
192.168.1.104/32
192.168.1.105/32
192.168.1.100/32
```

Use **DNS** `192.168.1.100` and **Endpoint** `donk.live:27272`. Routing Allowed
IPs select traffic sent into the VPN; they are not the security boundary, since
a client can change them. Do not put `:port/protocol` syntax in the routing field.
Firewall edits apply server-side without downloading a new client profile;
changed client routes/DNS require changing that device's profile.

AdGuard resolves `inkling.home.donk.live` to the dedicated Caddy listener
`.104:443`. It serves only Inkling and proxies to `.9:3000`. Shared Caddy
`.101:443` serves other applications. Bridge NAT hides peer addresses from
LAN services, so the allowlist is enforced in wg-easy before NAT.

AdGuard answers `gitea.home.donk.live` with the Gitea-only listener
`.105:443` for queries from the wg-easy bridge at `172.30.91.2`. Other
clients receive `.101`, preserving the runner's existing Gitea path.
Gitea's own login and repository permissions govern what Gareth can see.

After saving, Gareth must update AllowedIPs on his device. An existing profile
can be edited in place, keeping the same keys and DNS.

## Adding another restricted person

Create a dedicated identity/address; never share another person's key. Record
the client-facing destination, protocol and port, required DNS and denied paths.
Set explicit Firewall Allowed IPs, then choose convenient routing Allowed IPs.
No Task or repository entry is needed for the new identity. Keep the client
inactive until its allowlist is saved and inspect it before sharing the profile.

Examples: `192.168.1.9:3000/tcp` permits only that TCP application;
`192.168.1.100:53` permits TCP and UDP DNS; `192.168.1.0/24` permits every port
on that LAN and is a much wider grant. Avoid unintended broad CIDRs.
The generic INPUT guard deliberately prevents access to services inside the
wg-easy container itself, even if its tunnel IP appears in an allowlist; use
Caddy HTTPS for administration and the external AdGuard resolver for DNS.

## Verify and recover

Run the canonical service check:

```sh
task apps:wireguard:verify
```

For non-secret rule inspection on the access VM:

```sh
sudo docker exec wg-easy iptables -S FORWARD
sudo docker exec wg-easy iptables -S WG_CLIENTS_wg0
sudo docker exec wg-easy iptables -S INPUT
sudo docker exec wg-easy iptables -nvL WG_CLIENTS_wg0
```

From the restricted device, test the exact allowed endpoints, TCP versus UDP,
a forbidden port on each allowed host, another LAN host, public internet and
private HTTPS names. Test an unrestricted owner too. Repeat after container
restart and, during a maintenance window, guest reboot. Home Wi-Fi and external
mobile data are separate tests. DNS success does not prove an HTTPS grant.
For Gareth, open `https://inkling.home.donk.live` and
`https://gitea.home.donk.live`. Confirm that direct access to
`.9:3000`, shared `.101:443`, Git SSH and other private sites fails over the VPN.
The current server transports IPv4 only; full-tunnel clients must capture or
disable IPv6 so it cannot bypass the VPN.

Client allowlists and private keys survive container recreation in the durable
`/srv/homelab/wireguard` volume. Canonical installs do not reconstruct them;
restore that state separately when preserving identities. A native administrator
can export/impersonate client identities. Keep its login and recovery state away
from agents and dashboard integrations. Revoke a person's peer to remove access;
do not remove its restrictions while leaving an active credential behind.

## References

- [Pinned upstream client firewall syntax](https://github.com/wg-easy/wg-easy/blob/v15.5.0/docs/content/guides/clients.md#firewall-allowed-ips)
- [Pinned upstream firewall implementation](https://github.com/wg-easy/wg-easy/blob/v15.5.0/src/server/utils/firewall.ts)
- [Canonical deployment role](../ansible/roles/wg-easy/README.md)
