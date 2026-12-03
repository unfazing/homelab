# Hermes role

Builds a security overlay on digest-pinned Hermes 0.22.5: fixed Node 26.12.1,
checksum-pinned brotlicffi 1.2.1.0, certifi 2026.10.23, pip 26.2.2 and updated
Debian trust. Build checks use no private data mounts. Deployment on
`lab-agents-01` seeds provider-neutral configuration and the password-gated
dashboard; operator-configured Codex and Telegram settings are preserved.
No agent API is published. The existing `homelab-hermes` VirtioFS dataset is mounted at `/opt/data`
and owned by the image's runtime UID 10000. `config.yaml` is seeded once with
SQLite DELETE journaling, the dashboard password hash, and a stable session
signing key; Hermes may subsequently maintain its own config. The plaintext
bootstrap password remains only in the ignored controller secret file.

The same Compose project also runs a dedicated Chromium browser desktop using
LinuxServer Selkies (a web desktop viewer, rather than noVNC). Its
profile lives at `/srv/homelab/hermes/browser`, so a manual website login
survives browser-container recreation. The desktop is password-gated and
available only through Caddy at `https://browser.hermes.home.<domain>`; the
backend firewall admits only Caddy. Hermes reaches the exact browser through
the private Compose-network CDP endpoint `browser:9222`; CDP has no host port.
An nginx relay in the browser container forwards to Chromium’s loopback-only
port 9223 and advertises a reachable private WebSocket address. Before Chromium
starts, an init hook removes only stale singleton locks from the exclusive profile;
a stable container hostname and the persistent full `/config` mount permit recreation.
An idempotent merge sets `browser.cdp_url` for the default and existing `shopper`
profiles without changing providers, credentials or other settings. Other profiles
are left alone; adjust `hermes_browser_profiles` explicitly if needed. This avoids
recreating an operator-updated Hermes container just to add an environment value.
The browser is intentionally a dedicated shopping profile, not an operator's
general-purpose browser. Website sessions can expire or require manual
verification, and browser automation remains subject to each website's rules.

To reopen Chromium after closing its window, right-click the blank desktop and
choose **Chromium**. Ansible patches both the live labwc menu and its persistent
startup backup to invoke the same autostart script, preserving the shared profile
and CDP flags. The default image launcher omits those flags. Other menu entries
are retained; menu changes reload labwc without closing running applications.

## Handing the browser to Hermes

1. Open the private desktop URL and log in; retrieve its credentials with
   `task apps:hermes:browser:credentials`. Log into the website directly there.
2. Tell the **shopper** agent through Telegram or the Hermes dashboard that login
   is complete and it has control of the existing shared browser. State the task
   and its limits, such as checking offers without purchasing.
3. Leave Chromium running. You may watch through the desktop or close your local
   viewing tab while Hermes works; closing Chromium itself ends browser access.
4. To take over, ask Hermes to pause and wait for acknowledgement before typing
   or clicking. Both retain access; the handoff is conversational, with no button
   or technical lock. Expired sessions and verification require manual login
   again. Purchase approval is separate from browsing permission.

## Deployment and boundaries

The dashboard listens on the guest at port 9119, but an nftables pre-routing
rule admits only Caddy's address. Caddy terminates private HTTPS. The backend
firewall and interim management egress boundary are required before Docker
starts after a reboot. No Docker socket or CI jobs are granted. The separate
`hermes-git` and `gitea-agent` roles manage the scoped Git identity; repository
and organization permissions remain operator-managed.

Run `task apps:hermes:deploy`, then reconcile Caddy and AdGuard with their
existing production deployment Tasks. Use `task apps:hermes:credentials` for
the dashboard and `task apps:hermes:browser:credentials` for the browser
desktop. Inspect `state.db` journal mode and memory use before turning on model
access or other agent tools.

The desktop hostname needs its own DNS-01 certificate: `*.home.<domain>` does not
cover `browser.hermes.home.<domain>`. Agree who controls the browser before acting;
this is a conversational handoff, not a technical lock. The installed
`homelab-shared-browser` skill records login, verification and purchase boundaries.

The secret file must contain exactly the password bytes, without a trailing newline:
LinuxServer preserves that newline in `FILE__PASSWORD`. Deployment tests both
anonymous rejection and successful login. A credential checksum triggers browser
recreation when its managed credential changes. The viewer includes a container
terminal with sudo; treat its login as control of this browser container and its
sessions. It has only the browser profile mount, no Hermes state or Docker socket.
