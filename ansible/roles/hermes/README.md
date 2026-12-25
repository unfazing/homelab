# Hermes role

`task apps:hermes:deploy` deploys the pinned upstream Hermes v1.0.8 desktop
image. Ansible checks the runtime and CA trust, verifies the `homelab-hermes`
VirtioFS mount, and keeps Hermes state under `/opt/data` with UID/GID 10000 and
SQLite DELETE journaling. It installs the Computer Use driver pinned by Hermes
as that same user. The driver lives on the durable mount.

The gateway Webapp uses the existing password at
`https://hermes.home.<domain>`. Retrieve the login with
`task apps:hermes:credentials`. Caddy can reach guest port 9119. The firewall
blocks other sources from that backend. Agent Screen uses the same private
HTTPS route and a Unix VNC socket inside the container. The OpenAI-compatible
API and browser debugging endpoints receive no host ports.

## Agent Screen

1. Select **shopper** in the Webapp and start **Screen** on demand.
2. Choose **Take over**, open Chromium and sign into the website directly.
3. Choose **Hand back** before asking the agent to continue. Approve purchases
   separately.

Ansible sets `browser.headed` and on-demand gateway placement for an existing
`shopper` profile. It clears only the old managed Selkies CDP URL from the
configured profiles. Agent Screen has a fresh Chromium profile under
`/opt/data/profiles/shopper/bot-desktop/browser-profile`. This directory is on
VirtioFS. Each screen runs as the Hermes runtime user, so a separate profile
gives a separate session and browser directory within the same trust boundary.
Start one screen at a time on this VM. Hermes has a 3 GiB container ceiling
and 512 MiB of shared memory for the native desktop and browser.

Existing chats, provider settings, local skills and schedules are preserved.
Keep the current shopping jobs paused until manual website login and
handoff have passed. Adapt any project helper or skill that still calls
`browser:9222` before using it on this setup.

## Selkies rollback

The old `hermes-browser` container is stopped. To restore it, run
`task apps:hermes:selkies:deploy`. This selects the retained Compose profile
and configures the default and existing shopper Hermes profiles to use private
CDP again. Use `task apps:hermes:browser:credentials` for the separate desktop
login. The nested `https://browser.hermes.home.<domain>` route is only usable
when the legacy container is running. Its dedicated browser state lives at
`/srv/homelab/hermes/browser` and is independent of the Agent Screen profile.
To return to Agent Screen, run the normal Hermes deploy task again.
