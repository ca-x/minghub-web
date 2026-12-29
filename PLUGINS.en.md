# MingHub / Ming plugin protocol V2

[中文](PLUGINS.md) · [V1 archive](PLUGINS.v1.md) · [Native schema](public/schemas/plugin-v2.schema.json) · [LocalSend example](public/schemas/plugin-v2.example.json) · [Developer Skill](public/skills/minghub-plugin-v2/SKILL.md)

**Breaking change.** Stop old instances and back up their data, upgrade both hosts and reinstall. V2 neither imports nor deletes V1 packages, launchers, settings or identities. V2 requires MingHub 0.3.66+ and Ming 0.1.42+. New plugins may need newer hosts. A manifest example is not a release. The [V2 catalog](public/plugins-v2.json) is for discovery only. Hosts supporting [Panel API 1](PANEL-V2.md) and the [signed release index](PLUGIN-SIGNING.md) can update compatible plugins independently, retaining V2 settings and identity. New host capabilities still require a host upgrade.

## Who renders a plugin's UI?

The plugin declares placement, components, icons and translated labels, supplies state and handles actions. **Ming or MingHub renders the interface** and owns theming, accessibility, file selection and consent. A package cannot inject JS, HTML, libraries or arbitrary native widgets into the host. Neither marketplace data nor a declaration grants permissions.

For example, enabling LocalSend adds targets such as `Tablet · LocalSend · 10.8.0.1` with an icon to the existing send screen even without a selected Ming network. Offers appear outside the plugin page. Disabling removes settings, targets, offers and progress, leaving the management card. Received files go to Ming's local receive folder. **Auto-accept is separate and off by default**: nearby strangers do not inherit trust from a MingHub account.

## Distribution and trust

- **Community launcher:** add `minghub-plugin` and exactly one of `minghub-client`, `minghub-server`, `minghub-both` to a public GitHub repository. Put [minghub-plugin.json](public/schemas/launcher-v2.example.json) in the default branch root, up to 4 KiB. The [launcher schema](public/schemas/launcher-v2.schema.json) allows only `schema:2`, `type:"launcher"`, `title`, `url` (credential-free HTTPS domain followed by `/`) and `target` matching the topic. Users explicitly open an external link. No native code, UI slots, account, file or device access.
- **Official native:** the host verifies the manifest, platform and digest using a bundled release or the signed release index. Requires an active tier 2 or 3 plan; paying does not authorize arbitrary code. Server management additionally requires a system administrator selected by the deployment via `MINGHUB_PLUGIN_OWNER`. Workspace admin alone is insufficient. Desktop instances are scoped by Hub and account. Managed and local instances have separate storage and lifecycles. Mobile is not a local native plugin host; the WOL sender is built into Ming.

## Native manifest

`plugin.json` requires `schema:2`, `id` (lowercase letter followed by lowercase letters, digits or hyphens, 52 characters maximum), `name`, `version` (three numeric segments), `summary:{zh,en}`, `runtime:"rutis"`, `license:"official"`, `platforms`, `adapter`, `target`, `management`, `execution`, `capabilities`, `settings` and `ui`. Platforms are a nonempty subset of `linux-x64`, `linux-arm64`, `macos-arm64`, `windows-x64`; `proxy` and `terminal-handoff` are Linux only. Use the following combinations and array order, not a mix of permissions from different adapters.

| adapter / example | target / management | execution | capabilities | settings.control / ui.surfaces.settings |
|---|---|---|---|---|
| transfer / LocalSend | client / local | host | device.discovery, transfer.send, transfer.receive | transfer / transfer-options |
| remote-desktop / RainRemote | client / local | host | device.discovery, desktop.control, desktop.host, desktop.share | desktop / desktop-options |
| terminal-handoff / Neko Terminal | client / local | host | terminal.handoff | none / no settings surface |
| tailnet / Tailscale | both / server, local, managed | host | tailnet.node, tcp.forward | udpPort / tailnet-node |
| magic-packet / WOL | server / server | ming-agent | wol.broadcast | udpPort / wake-form |
| proxy / Rayfish | both / server, local | host | rayfish.rootless, tcp.forward | page / proxy-page |
| panel / local data | client / local | host | panel.read, panel.action (optional) | panel / panel |

`settings.schema` and `ui.schema` must be `2`. `ui.icon` names a host asset: `network`, `monitor`, `server`, `layers`, `droplet`, `terminal` or `puzzle`. `ui.surfaces` maps placements to fixed components. Reject unknown components, extra fields, mismatched permissions and V1 manifests rather than partially enabling them.

| Placement → component | State and actions |
|---|---|
| settings → transfer-options | `label` and `hint` are `[中文, English]`. Use `saveFields` with `revision` for `alias` and `autoAccept`; older builds use `save` for `autoAccept` |
| targets → device-list | Ready `devices[{id,name,ip,secure}]`, icon, protocol, address and insecure HTTP warning. `send` only to the selected peer |
| inbox → receive-card | `accept/decline` by `offer` ID; copy text or `dismiss` by `inbox` item ID without deleting files. `cancelReceive` during `receiving` |
| progress → transfer-status | `sending`, `sent`, `total`; `cancel` does not retract delivered content |
| settings → tailnet-node | Nodes, UDP port (on reconnect), sign-in, probe, disconnect and logout. Server assigns/revokes; managed view is read-only and receives no Auth Key |
| settings → wake-form | Server selects an online sender, UDP 7/9 and a unicast MAC. Ming broadcasts only a standard 102-byte packet. Acknowledgment does not mean the target booted |
| settings → proxy-page | Linux ports, up to 16 TCP forwards, invitation and peers. Only `save/connect/disconnect/join`; no secrets in options |
| remote → peer-action | Show actions only for eligible peers. RainRemote opens its own window; Neko Terminal uses a separate local app, which can be portable. Each action has its own checks |

Transfer requires all four of its placements. A provider with the same capabilities reuses these components. A new interaction requires a schema change, a host renderer, action validation and tests, not plugin-supplied event handlers. The other adapters use their own internal process protocols, not the transfer commands below.

## Remote desktop: a separate trusted window

[RainRemote manifest](public/schemas/desktop-v2.example.json) · `remote-desktop` fixes three surfaces: `settings:desktop-options` opens the window, `remote:peer-action` adds the drop icon next to SSH/RDP, and `session:native-window` runs in the **pinned plugin process**, not a webview. No executable UI or control keys enter Ming.

1. Both endpoints need the enabled plugin, tier 2/3 and an unlocked session. For `pluginDesktop {id,op:"sync",addresses,english}`, addresses are **local** tunnel IPv4s, never scan targets. The HTTPS Hub (or loopback) checks account, enrollment, membership and online status and exchanges temporary certificates within the same virtual network. A directory entry expires in at most 15 seconds and is not permission to connect.
2. After a pinned mutual TLS probe on virtual TCP 53481, show a target only for the matching online node ID **and** IP, with `control` or `share`. Open via `pluginDesktop {id,op:"open",ticket}`; omit the opaque `ticket` to open settings. No caller-supplied address, key or command. Hide actions on failure, expiry or disable. SSH/RDP remain independent.
3. Control is opt-in, with a random or fixed key and per-session local consent. Sharing is view-only. Closing the window, locking, disabling or losing the lease ends the session. No key, input or frame relay through the Hub. Hardware decode preference is tier 3 only, with software fallback. Driver and codec support still matter.
4. On Windows x64, Ming reuses a compatible GStreamer MSVC x86_64 installation in a default location. Otherwise, clicking Install downloads and verifies a private runtime (including H.264 and VC++ libraries) from the [upstream GStreamer wheels](https://pypi.org/project/gstreamer-bundle/1.28.10/). Expect 8.2 MiB, or about 104 MiB if byte ranges are unavailable. No Python, SDK, admin rights or system PATH changes. If needed, check the plugin download proxy and retry or install the [complete MSVC x86_64 runtime](https://gstreamer.freedesktop.org/download/) in the default location. Disabling retains the cache; uninstalling removes only the private copy. The host pins sources and SHA-256 digests; manifests cannot supply download URLs or scripts. `status` never downloads a runtime. `Installing` may include `runtimePercent`; use `cancelInstall` to cancel and include `revision` when repairing an installed instance.

**2.1.0 upgrade**: Update both clients to Ming 0.1.48, then install and enable the new plugin on each. The drop icon expires at most 12 seconds after the last successful probe. Optional top-level `ttlMs` in `sync` is the shortest remaining lifetime in the list, never an extension of the directory lease. Requesting control or sharing consumes a single ticket, including on failure. Select the peer again to retry. Peers supporting [RainRemote 0.2.0](https://github.com/lib-x/rainremote/releases/tag/v0.2.0) use bidirectional heartbeats and report measured RTT. Older peers use basic heartbeats. Five seconds without incoming heartbeats or, in bidirectional mode, without acknowledgement of an outstanding heartbeat, disconnects the session and releases held input. A static screen does not time out. No automatic reconnect or consent replay.

**2.2.0** uses RainRemote SDK 0.3.1 with an adaptive in-flight window (up to four frames). The viewer still acknowledges frames after presentation. No permissions change.

## Neko Terminal: open a local app from a peer

The [Neko Terminal 2.0.1 example](public/schemas/terminal-v2.example.json) uses `id: "neko-terminal"`. The `terminal-handoff` adapter declares only `terminal.handoff` and must list both `linux-x64` and `linux-arm64`. It fixes `ui.icon` to `terminal`, `ui.surfaces` to `{"remote":"peer-action"}` and `settings` to `{"schema":2,"control":"none"}`. There is no settings page or plugin session window.

1. **Set up the local app.** Requires Ming 0.1.46+, MingHub 0.3.68+ and an active Professional or Ultimate plan. In Ming → Plugins, install and enable [Neko Terminal 2.0.1](https://github.com/ca-x/minghub-web/releases/tag/plugin-neko-terminal-v2.0.1). Install 2.0.1 manually even if you used 2.0.0 before. The plugin neither installs the app nor enables a shared service.
   - **Portable Linux:** extract each complete app into its own directory. Register `ming://` in Ming → Settings → General and `neoko-terminal://` in Neko Terminal as the same user. Check the association in the plugin card, compare the executable path and SHA-256 with a trusted source, then confirm. This is a local per-account trust decision, not publisher verification. Repair the association after moving an app. Recheck trust after a move or update. You can revoke it in the card.
   - **Verify both apps.** In [Neko Terminal 0.1.0](https://github.com/ca-x/lazycat-neko-webshell/releases/tag/neko-terminal-v0.1.0) (Linux x86_64), open terminal settings and inspect Ming. Verify the extracted `ming` path and SHA-256 before trusting it. Both sides check the executable, not the archive. The legacy Relay client is a different app.
2. **Show the action.** MingHub must already have authorized the target device. A peer being online is not enough. Show the action under Remote devices or Peers only if the online peer's identity and virtual IP match a current, short-lived terminal discovery record on the same virtual network.
3. **After an explicit click**, Ming rechecks authorization, network, target and receiving app before passing a one-time, non-sensitive routing hint to the verified local Neko Terminal app. Disabling the plugin, switching accounts or networks, or discovery expiry invalidates pending actions. Never replay them automatically. A manifest cannot specify commands, addresses or credentials.

**Discovery does not grant session access.** Neko Terminal authenticates and pairs independently. Ming passes no login credentials, pairing keys or terminal content and offers no arbitrary shell execution.

## Transfer: two boundaries

**UI → native bridge:** `pluginEvents {id,cursor:"",name,dir,routes}` returns a full snapshot. Continue with the previous `cursor` for a long poll of up to about 18 seconds; an unchanged cursor is valid. `instance` changes on restart. The cursor identifies a snapshot, not a replay offset. Remove runtime UI on `closed`. `pluginTransfer {id,instance,op,...}` accepts only the current instance. `send` needs `peer` and `text` or a staged file `digest`, never a source path. The host verifies the selected file and holds a temporary copy through completion. `accept/decline` require `request`, `dismiss` requires `item`.

**Host ↔ transfer process:** private working directory, UTF-8 JSON Lines, [state patches](public/schemas/transfer-patch-v2.schema.json) only on stdout, diagnostics on stderr. The host validates each line. An empty object, unknown field or invalid type closes the subscription without rendering a partial update. `start` must be first. Here `>` denotes stdin and `<` stdout; prefixes are not transmitted.

```text
> {"schema":2,"op":"start","dir":"/tmp/receive","alias":"Desk","routes":["10.8.0.1"],"autoAccept":false}
< {"ready":true,"alias":"Desk","devices":[]}
< {"offer":{"id":"r","sender":"Phone","name":"note.txt","size":6,"count":1,"text":true}}
> {"op":"accept","request":"r"}
< {"offer":null}
< {"inbox":[{"id":"m","sender":"Phone","text":"你好"}]}
> {"op":"dismiss","item":"m"}
< {"inbox":[]}
```

- `configure(autoAccept)` and `routes(routes)` update parameters. Finish transfers before changing the folder or alias, which restarts the instance. `send(peer,text)` or `send(peer,path,name,size)` uses an absolute temporary path supplied only by the host. Other commands: `decline`, `cancel`, `cancelReceive`, `stop`. EOF should release listeners and exit too.
- Replace top-level fields; omission means unchanged, `null` clears nullable state and arrays replace previous arrays. Additional fields: `devices`, file items `{id,sender,name,size}`, `receiving:{done,size}`, `sending:waiting|sending|done|rejected|unknown|failed|null`, `sent`, `total` (bytes). A process cannot set `instance/cursor`. Up to 16 pending commands, 1 MiB per output line. Slow consumers see the latest state, not every intermediate frame.
- `queued` means enqueued only. A timeout or disconnect does not prove failure. On `unknown`, verify with the recipient. Never automatically replay a send, wake or acceptance. LocalSend is peer-to-peer, not relayed by the Hub. Allow TCP/UDP 53317. LAN discovery uses multicast; routed networks use at most 64 known IPv4 routes supplied by Ming, probing and registering directly, not scanning a subnet. Isolation, non-default ports or firewalls may prevent discovery. A display name is not proof of identity.

## Authorization, storage and recovery

1. Server management: `POST /api/v1/plugins/v2`, e.g. `{"schema":2,"id":"wol","op":"status"}`. Agent sync: `POST /api/v1/ming/plugin-sync/v2` with `schema:2`. The `v1` segment is the Hub API namespace. Desktop-local commands do not use the server management route. `pluginLeaseSeconds` is capped at 30 seconds and bounded by both plan and upstream lease expiry. Expiry stops runtime access, not cleanup. No indefinite offline renewal.
2. Installed, enabled and ready are distinct. Disable stops the process and subscription, retaining identity and options. Uninstall removes that instance, not received files, other instances or upstream grants. Disconnect is not logout. Revoke upstream access separately if needed.
3. Server: `.ming-plugins/v2/<scope>/`. Desktop local data: `ming/plugins/v2/<scope>/{local,managed}/`. Each instance has an [options.json snapshot](public/schemas/options-v2.schema.json). [downloads.json](public/schemas/downloads-v2.schema.json) is per account and shared between desktop modes. The download proxy is only for official packages; explicit proxy failure does not fall back to direct.
4. Single writer, file locks, synced temporary file and atomic replacement. `save` takes the last read `revision` (opaque UUID). On conflict (HTTP 409) reread and reconfirm. Check state after timeout. Do not overwrite silently or reset corrupt snapshots. Live state and pending offers are transient. Stop writes before backup or rollback; protect the database and private directories separately. Restore complete same-version backups only, verify ownership, licenses and assignments, and never run copies of one identity concurrently.

## Verification, release and Skill

`--manifest` and `--settings` print only the manifest and settings JSON respectively, without starting networking. The proxy manifest contains just a page descriptor; `settings.json` contains the restricted page. Verify each platform binary, manifest, settings, `SHA256SUMS` and `NOTICES.txt` for release `plugin-{id}-v{version}`. The signing workflow checks the published assets, appends their IDs, digests and manifest to the signed release index and updates the [catalog](public/plugins-v2.json) ([schema](public/schemas/plugins-v2.schema.json)). No trusted package means `Unreleased`; refreshing cannot bypass installation checks.

Run `uv run --with jsonschema python tests/plugins.py` for offline contract checks. Also test expiry, port conflicts, refusal, filename collisions, stale actions, disable cleanup, discovery and transfers between real devices. Save [SKILL.md](public/skills/minghub-plugin-v2/SKILL.md) as `~/.codex/skills/minghub-plugin-v2/SKILL.md` to use `$minghub-plugin-v2`.
