<img src="public/brand.webp" width="88" align="right" alt="">

# MingHub

[简体中文](README.md) · [Website](https://ca-x.github.io/minghub-web/en/) · [Downloads](https://ca-x.github.io/minghub-web/en/#download) · [Setup](https://ca-x.github.io/minghub-web/en/#deploy) · [Plans and pricing](https://ca-x.github.io/minghub-web/en/#plans) · [Plugin specification and community listing](PLUGINS.en.md)

MingHub is a self-hosted EasyTier console. Run it on a Linux server to approve devices, assign fixed IP addresses and inspect connection paths. The built-in relay can carry traffic when devices cannot connect directly.

To reach your home NAS while traveling, join the NAS and your laptop to the same network. If the NAS cannot run a client, an always-on computer at home can advertise its subnet instead.

![MingHub console showing devices, virtual IP addresses and connection status](public/english.webp)

## Which package do I need?

| Goal | Download |
| --- | --- |
| Host MingHub on Linux | [Server](https://github.com/ca-x/minghub-web/releases/latest) `minghub-linux-*.tar.gz` for amd64 or arm64 |
| Deploy Docker offline | The Linux archive with the Compose files and `minghub-image-*.tar.gz` for the same version and architecture |
| Join a network from a desktop | [Ming](https://ca-x.github.io/minghub-web/en/#download) for Windows x64, macOS on Apple Silicon or Linux x64 |
| Join from a headless machine | [ming-cli](https://ca-x.github.io/minghub-web/en/#download) for Linux, Windows or macOS. Choose Linux GNU for a standard Arch Linux installation |
| Test on mobile | Android ARM64 debug APKs and unsigned iOS packages are optional and may arrive later than desktop builds. Sign the iOS build before installing it |

GitHub's **Latest** label points to the server. Ming and ming-cli use separate [ming-v releases](https://github.com/ca-x/minghub-web/releases?q=ming-v). Verify downloads against `SHA256SUMS` from the matching release. Separately published mobile packages have their own `.sha256` files.

This repository hosts the website and public binaries. Pick an installer or package under **Assets**. GitHub's automatic **Source code** archives contain a snapshot of the website repository, not the MingHub or Ming application source.

![Ming desktop showing a virtual address, latency, traffic and peer connections with sample data](public/desktop.webp)

## Connect your first device

1. Extract the Linux server archive. Follow the [setup guide](https://ca-x.github.io/minghub-web/en/#deploy) to run the binary or use Docker Compose. Set `MINGHUB_HOST` to a reachable domain or IPv4 address without a scheme, port or path.
2. Allow clients to reach `22020/TCP` for configuration. The first built-in relay also needs `11010/TCP` and `11010/UDP`.
3. Open `http://127.0.0.1:8080` on the server and sign in as `admin` with the initial password. For remote access, use an SSH tunnel or a protected HTTPS reverse proxy. Keep the management port off the public internet.
4. Create a network and generate an enrollment link. Open it in Ming, then verify the machine ID and approve the device in the console. Join a second device to reach the first by virtual IP.

The public Docker image supports `linux/amd64` and `linux/arm64`:

```sh
docker pull ghcr.io/ca-x/minghub:latest
```

Stop the server and back up its volume or database before upgrading. For production, pin the image version and keep the matching release alongside your backup.

## Ming Agent

For [task delegation and custom models](https://ca-x.github.io/minghub-web/en/#ming-agent), stop the server, back up its database and configuration, install MingHub 0.3.72 and finally update Ming to 0.1.49. Ming Agent is built in and off by default. It requires an active Professional or Ultimate license with entitlement `4001`. Updating the software does not add this entitlement to an existing license.

1. Set `MINGHUB_PUBLIC_URL` on the server to the full HTTPS sign-in URL used by Ming, including any path prefix. For MingHub AI, also set `MINGHUB_AI_BASE_URL`, `MINGHUB_AI_MODEL` and `MINGHUB_AI_API_KEY`. Restart MingHub.
2. An administrator or workspace owner enables Ming Agent in **Personal settings** on the web. Only online devices on the same account and virtual network can participate. On each desktop, open **Settings → Account → Ming Agent** and allow Ming to interact with the hub for this session.

**Set up a custom model in Ming (optional)**

On the computer providing the model, open **Ming Agent → Custom AI on this device** in Ming. Enter an OpenAI-compatible API base URL (such as `https://example.org/v1`) and a model name. HTTPS requires an API key. HTTP is allowed only on loopback, where the key is optional.

**Test and use** sends one real request to the model. **Your provider may charge for it.** If the test succeeds, Ming uses the configuration for this session only. Alternatively, set `MING_AI_BASE_URL`, `MING_AI_MODEL` and `MING_AI_API_KEY` locally before starting Ming.

Starting a test or removing the configuration revokes permission for the web app to use this device’s private quota and stops sharing its model with other devices. Grant those permissions again if needed. Task permissions are separate and remain unchanged.

**Delegate to device A from the web**

On A, enable **Allow Ming Hub to delegate text tasks**. To let the web app select a local or borrowed model, also enable **Allow Web tasks to use local and shared model quotas**. Both are off by default.

1. Select the network in Ming Agent. Choose A from the device list or type `@` at the start of the message and filter by name or short ID. Check the short ID, then click the device or use ↑↓ and Enter. Selecting a device does not send the task.
2. **Executor** defaults to Ming Agent. Other options are limited to CLIs detected and allowed on A. Choose **Model source** independently using the table below. If there is no default source, select one.
3. Enter the text and send it. Changing devices clears your choices. If capabilities or permissions change and invalidate a choice, select again. Nothing is substituted automatically. History shows the executor and model source used.

| Model source | Required permissions |
| --- | --- |
| MingHub AI | Uses the server configuration. No private quota permission needed. Older clients support only Ming Agent with MingHub AI. |
| A’s local model | In Ming on A, explicitly allow the web app to use private quota. |
| B’s shared model | Allow the web app to use private quota on A as above. On B, also authorize A under **Share with a device**. |

When borrowing from B, keep A as the target. Delegated text goes to B and its provider and uses B’s quota. Web prompts and replies also pass through MingHub. Check that the provider permits sharing first. A does not need B’s API key.

**CLI versions:** Ming checks for CLIs only at trusted paths and requires an exact version match: Codex `0.180.0`, Claude Code `2.1.358`, Pi `1.11.0` and Dim `0.1.0-alpha.42` (Dim Agent, Linux and macOS only). Desktop tool options depend on local detection and vary by system.

**Limits:** Each task handles one text request, with no tools, project access or remote shell. CLIs use a temporary directory, not an OS sandbox. Use only trusted programs. A forced exit may leave temporary files behind. The web app waits up to 75 seconds and does not retry failed requests. `@all ip` only lists the virtual IPs of authorized devices. It does not call a model or broadcast a task.

Task sharing and attachment delivery require separate permissions and cover only the current task and selected attachments.

[Remote desktop](https://ca-x.github.io/minghub-web/en/#rainremote) is independent of Ming Agent. Install or update RainRemote 2.1.0 in Ming → Plugin management on both desktops and enable it. Each control request needs local approval.

## Device board

Switch to the board in Networks and devices. Filter by network, OS or status and sort by load. The screenshot uses sample data. On supported desktop clients, users can opt in to device details and load reporting separately. The server holds the last hour of samples in memory and clears them on restart.

![Device board showing CPU, memory, disk, network rates and the device list](public/board-en.webp)

## Licensing and feedback

MingHub, Ming and ming-cli software code is licensed under [GNU GPLv3](https://www.gnu.org/licenses/gpl-3.0.html). Paid instance licensing and support do not limit your rights to copy, modify and redistribute the software. The EasyTier networking layer uses [GNU LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html). [License details and corresponding source requests](https://ca-x.github.io/minghub-web/en/#license).

Free supports 50 approved devices, Professional supports 200 and Ultimate has no device limit. Each machine counts once per instance, even across multiple networks. [Check purchase and renewal prices](https://ca-x.github.io/minghub-web/en/#plans).

When [reporting an issue](https://github.com/ca-x/minghub-web/issues/new), include both versions, your operating system, the deployment method and steps to reproduce. Remove enrollment links, QR codes, keys, passwords and license contents before posting screenshots or logs.
