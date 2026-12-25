# Caddy role

Builds Caddy 2.11.7 with Go 1.27.3 from digest-pinned official builder and runtime images, updated Alpine certificate trust and only `caddy-dns/cloudflare` v0.2.4 added. The role stores the Cloudflare token outside persistent application data, publishes TCP 443 only on the services VM address, reaches Gitea through the dedicated `homelab-proxy` Docker network, and never mounts the Docker socket.

Homepage owns native password authentication and secure cookie sessions;
Caddy provides HTTPS without a second Basic Auth gate. The shared internal
bridge uses the `ansible/vars/homepage.yml` contract. Homepage reads its
password/session secret from protected mounts; Caddy does not receive them.
The full admin API is bound to container loopback
only. A listener bound to `172.30.90.2:2020` permits exactly GET
`/reverse_proxy/upstreams` for Homepage and otherwise returns 404. No management
port is published. This explicitly approved exception is recorded in D-082.
The separately trusted root host collector reads active configuration locally
for a curated route/TLS inventory; no `/config/` route is opened to Homepage.
The image/bootstrap remains independent of Homepage application data.

The explicit `adguard.home.<domain>` route proxies to the access VM's HTTP
backend on port 3000. The access VM firewall admits that port only from Caddy
and guest-local traffic; the HTTPS route itself has no client certificate or
client-IP allowlist, and AdGuard still requires its own login. The hostname is
published only by the replacement `.100` resolver until client DNS cutover.

Private DNS points `inkling.home.<domain>` to `192.168.1.104`. The Caddy
role persists that secondary address with Netplan and maps `.104:443/tcp`
to the container's dedicated HTTPS port `8443`. The listener reuses the
wildcard certificate, proxies Inkling to `192.168.1.9:3000`, and returns
404 for other private hosts. The shared `.101:443` listener retains Inkling
for cached answers and Homepage probes. The application is managed separately.

`hermes.home.<domain>` carries the authenticated Webapp and its Agent Screen
WebSocket. `browser.hermes.home.<domain>` is retained for a Selkies rollback.
The legacy route returns 502 while its backend is stopped and requires
authentication when the sidecar is running. The production check accepts both
states. Caddy has no route to browser debugging ports.

The Gitea-only listener maps `192.168.1.105:443/tcp` to container port
`8444`. It proxies only the Gitea hostname to the existing backend. AdGuard
returns the dedicated address to wg-easy clients and keeps `.101` for
ordinary LAN clients, including the runner.

Staging and production ACME state use separate directories below `/srv/homelab/reverse-proxy`. Use `task apps:caddy:check-production` to preview changes to the live route without swapping to an untrusted staging certificate. Production deployment requires a separate explicit confirmation.
