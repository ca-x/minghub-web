<img src="public/brand.webp" width="88" align="right" alt="">

# 鸣枢 MingHub

[English](README.en.md) · [官网](https://ca-x.github.io/minghub-web/) · [下载](https://ca-x.github.io/minghub-web/#download) · [部署指南](https://ca-x.github.io/minghub-web/#deploy) · [套餐与价格](https://ca-x.github.io/minghub-web/#plans) · [V2 插件规范与社区接入](PLUGINS.md)

鸣枢是自建的 EasyTier 组网控制台。把它装在一台 Linux 服务器上，就能在网页里批准设备接入、分配固定 IP、查看连接路径。设备无法直连时，可以使用内置中继。

例如，想在外面用笔记本访问家里的 NAS，可以让两台设备加入同一个网络。如果 NAS 不能安装客户端，也可以让家里的一台常开电脑共享它所在的子网。

![鸣枢控制台：查看网络中的设备、虚拟 IP 和连接状态](public/overview.webp)

## 该下载哪个包？

| 使用场景 | 下载内容 |
| --- | --- |
| 在 Linux 服务器上部署鸣枢 | [服务端](https://github.com/ca-x/minghub-web/releases/latest) `minghub-linux-*.tar.gz`，按 CPU 选择 amd64 或 arm64 |
| 用 Docker 离线部署 | 同一版本、同一架构的 Linux 包和 `minghub-image-*.tar.gz`，前者包含 Compose 配置 |
| 在电脑上加入网络 | [鸣台 Ming](https://ca-x.github.io/minghub-web/#download)，支持 Windows x64、macOS Apple Silicon 和 Linux x64 |
| 在无桌面的服务器上加入网络 | [ming-cli](https://ca-x.github.io/minghub-web/#download)，支持 Linux、Windows 和 macOS。普通 Arch Linux 选 Linux GNU |
| 测试移动端 | Android ARM64 调试包和 iOS 未签名包按平台单独发布，可能晚于桌面版或缺席。iOS 需要自行签名 |

GitHub 的 **Latest** 指向鸣枢服务端。鸣台和 ming-cli 使用独立的 [ming-v 系列发行版](https://github.com/ca-x/minghub-web/releases?q=ming-v)。下载后可用对应版本的 `SHA256SUMS` 校验文件。单独发布的移动包使用同名 `.sha256` 文件。

本仓库托管官网和公开发行包。请在 **Assets** 中选择安装包。GitHub 自动生成的 **Source code** 压缩包是官网仓库快照，不含鸣枢或鸣台的程序源码。

![鸣台桌面客户端：查看虚拟地址、延迟、流量和直连或中继状态，使用演示数据](public/client.webp)

## 接入第一台设备

1. 解压服务端 Linux 包，按照[部署指南](https://ca-x.github.io/minghub-web/#deploy)直接运行或使用 Docker Compose。把 `MINGHUB_HOST` 设为设备可访问的域名或 IPv4，不带协议、端口或路径。
2. 允许客户端访问配置服务 `22020/TCP`。使用首个内置中继时，还需开放 `11010/TCP` 和 `11010/UDP`。
3. 在服务器本机打开 `http://127.0.0.1:8080`，用 `admin` 和首次设置的密码登录。远程管理请使用 SSH 端口转发或受保护的 HTTPS 反向代理，不要直接把管理端口暴露到公网。
4. 新建网络，在「接入设备」生成链接，用鸣台打开。回到控制台核对机器 ID 并批准。第二台设备加入后，就可以用虚拟 IP 访问第一台设备。

公开 Docker 镜像支持 `linux/amd64` 和 `linux/arm64`：

```sh
docker pull ghcr.io/ca-x/minghub:latest
```

升级前先停止服务并备份数据卷或数据库。生产环境建议固定镜像版本，保留与备份匹配的安装包。

## Ming Agent

[开启内置协作](https://ca-x.github.io/minghub-web/#ming-agent)需要鸣枢 0.3.71、鸣台 0.1.48 或更新版本，以及包含 `4001` 的专业版或旗舰版授权。默认关闭，无需安装 Agent 插件。由管理员开启后，鸣台仍需在「设置 → 账号」单独同意。

将 `MINGHUB_PUBLIC_URL` 设为鸣台登录时使用的完整 HTTPS 地址（含部署子路径）。模型只在供模方配置。在鸣枢使用 `MINGHUB_AI_BASE_URL`、`MINGHUB_AI_MODEL`、`MINGHUB_AI_API_KEY`；也可在提供模型的电脑上设置 `MING_AI_BASE_URL`、`MING_AI_MODEL`、`MING_AI_API_KEY`，重启后通过「共享给设备」单独授权。使用 OpenAI 兼容接口的基础地址（例如 `https://example.org/v1`），仅允许 HTTPS 或本机回环 HTTP。请确认供应商允许共享。任务只共享明确授权的对话和附件，不自动同步硬盘。

[远程桌面](https://ca-x.github.io/minghub-web/#rainremote)单独授权。两台电脑在鸣台「插件管理」安装或更新并启用 RainRemote 2.1.0，每次控制都需要被控方确认。无需开启 Ming Agent。

## 终端看板

在「网络与设备」切换到看板，按网络、系统或在线状态筛选设备，按负载排序。下图使用演示数据。真实指标需要支持上报的桌面客户端主动开启设备信息或实时负载上报。最近一小时的样本保存在服务端内存中，重启后清空。

![终端看板：CPU、内存、磁盘、网络速率和设备列表](public/board.webp)

## 授权与反馈

鸣枢、鸣台和 ming-cli 的软件代码适用 [GNU GPLv3](https://www.gnu.org/licenses/gpl-3.0.html)。付费实例授权与支持服务不限制许可证赋予的复制、修改和再分发权。EasyTier 内核适用 [GNU LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html)。[查看许可说明及对应源码询问方式](https://ca-x.github.io/minghub-web/#license)。

免费版支持 50 台已批准设备，专业版支持 200 台，旗舰版不限设备数。同一实例内，一台机器加入多个网络只计一次。[查看当前售价与续费价格](https://ca-x.github.io/minghub-web/#plans)。

[提交问题](https://github.com/ca-x/minghub-web/issues/new)时请附上两端版本、操作系统、部署方式和复现步骤。公开截图和日志前，请遮盖接入链接、二维码、密钥、密码和授权文件内容。
