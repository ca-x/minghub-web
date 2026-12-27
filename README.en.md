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

[Built-in collaboration](https://ca-x.github.io/minghub-web/en/#ming-agent) requires MingHub 0.3.71 and Ming 0.1.48 or later, plus Professional or Ultimate with entitlement `4001`. It is off by default and does not require an Agent plugin. Each client must opt in under Settings → Account after the administrator enables it.

Set `MINGHUB_PUBLIC_URL` to the HTTPS sign-in address used by Ming, including any path prefix. Configure the model only where it runs. On the hub set `MINGHUB_AI_BASE_URL`, `MINGHUB_AI_MODEL` and `MINGHUB_AI_API_KEY`. Alternatively, set `MING_AI_BASE_URL`, `MING_AI_MODEL` and `MING_AI_API_KEY` on the supplying computer, restart and grant access under **Share with a device**. Use an OpenAI-compatible API base such as `https://example.org/v1` over HTTPS or loopback HTTP only. Check that your provider permits sharing. Task access covers only authorized conversations and attachments, not whole-disk synchronization.

[Remote desktop](https://ca-x.github.io/minghub-web/en/#rainremote) is independent of Ming Agent. Install or update RainRemote 2.1.0 in Ming → Plugin management on both desktops and enable it. Each control request needs local approval.

## Device board

Switch to the board in Networks and devices. Filter by network, OS or status and sort by load. The screenshot uses sample data. On supported desktop clients, users can opt in to device details and load reporting separately. The server holds the last hour of samples in memory and clears them on restart.

![Device board showing CPU, memory, disk, network rates and the device list](public/board-en.webp)

## Licensing and feedback

MingHub, Ming and ming-cli software code is licensed under [GNU GPLv3](https://www.gnu.org/licenses/gpl-3.0.html). Paid instance licensing and support do not limit your rights to copy, modify and redistribute the software. The EasyTier networking layer uses [GNU LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html). [License details and corresponding source requests](https://ca-x.github.io/minghub-web/en/#license).

Free supports 50 approved devices, Professional supports 200 and Ultimate has no device limit. Each machine counts once per instance, even across multiple networks. [Check purchase and renewal prices](https://ca-x.github.io/minghub-web/en/#plans).

When [reporting an issue](https://github.com/ca-x/minghub-web/issues/new), include both versions, your operating system, the deployment method and steps to reproduce. Remove enrollment links, QR codes, keys, passwords and license contents before posting screenshots or logs.
