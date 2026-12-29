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

要使用[任务委派与自定义模型](https://ca-x.github.io/minghub-web/#ming-agent)，请先停机备份数据库和配置，升级到鸣枢 0.3.72，再升级到鸣台 0.1.49。Ming Agent 已内置，默认关闭，需要含 `4001` 的有效专业版或旗舰版授权。升级软件不会给旧授权增加此项。

1. 在服务器上将 `MINGHUB_PUBLIC_URL` 设为鸣台登录用的完整 HTTPS 地址（含部署子路径）。要使用鸣枢 AI，再设置 `MINGHUB_AI_BASE_URL`、`MINGHUB_AI_MODEL`、`MINGHUB_AI_API_KEY`。重启鸣枢。
2. 由管理员或工作区所有者在 Web「个人设置」开启 Ming Agent。仅同一账号、同一虚拟网络内的在线设备可参与。每台鸣台都要在「设置 → 账号 → Ming Agent」允许本次会话与鸣枢交互。

**在鸣台配置自定义模型（可选）**

在提供模型的电脑上，打开鸣台 Ming Agent 设置中的「本机自定义 AI」。填写 OpenAI 兼容 API 的基础地址（如 `https://example.org/v1`）和模型名。HTTPS 必须填写 API Key；HTTP 仅限本机回环地址，此时密钥可留空。

点击「测试并使用」会发出**一次真实的模型请求，可能计费**。测试成功后，新配置仅在当前会话生效。也可在本机设置 `MING_AI_BASE_URL`、`MING_AI_MODEL`、`MING_AI_API_KEY`，启动鸣台时载入。

开始测试或移除配置会撤销本机的 Web 私人额度授权和对其他设备的模型共享，需要时请重新授权。任务授权独立，不受影响。

**从 Web 委派给设备 A**

在 A 的鸣台打开「允许鸣枢委派文本任务」。要让 Web 选用 A 的本机模型或借入模型，请另开「允许 Web 使用本机及共享模型额度」。默认关闭。

1. 打开 Ming Agent，选网络。在设备列表点击 A，或在输入框开头键入 `@`，按名称或短 ID 筛选。核对短 ID 后点击设备或用 ↑↓ 和 Enter 确认，选中不会发送任务。
2. 「执行器」默认是 Ming Agent，也可选择 A 上已检测到且获准使用的 CLI。「模型来源」独立选择，见下表。没有默认来源时须手动选择。
3. 输入要处理的文本再发送。换设备会清空选择；能力或授权变化使选择失效时，必须重选，不会自动替换。历史记录显示实际使用的执行器和模型来源。

| 模型来源 | 需要的授权 |
| --- | --- |
| 鸣枢 AI | 使用服务器配置，无需开启私人额度。旧版设备仅支持 Ming Agent 搭配鸣枢 AI。 |
| A 的本机模型 | 在 A 的鸣台明确允许 Web 使用私人额度。 |
| 借用 B 的模型 | 同样要在 A 允许 Web 使用私人额度，还要在 B 的「共享给设备」中授权 A。 |

借用时，任务仍发给 A，委派文本会发给 B 及其上游，使用 B 的额度。Web 发起的问题和回答也经过鸣枢。请先确认供应商允许共享。A 不需要填写 B 的 API Key。

**CLI 版本**：鸣台仅识别可信路径下版本完全匹配的 Codex `0.180.0`、Claude Code `2.1.358`、Pi `1.11.0`、Dim `0.1.0-alpha.42`（Dim Agent，仅 Linux 和 macOS）。桌面工具选项以本机检测结果为准，并非所有系统都可用。

**委派范围**：即使选用 CLI，也只处理一条文本，不提供工具调用、项目读写或远程命令。CLI 使用临时目录，并非系统沙箱，请只启用受信任的程序。强制终止鸣台可能留下临时文件。Web 最多等待 75 秒，失败不自动重试。`@all ip` 只查已授权设备的虚拟 IP，不调用模型，也不群发任务。

任务共享和附件投递另行授权，仅共享当前任务和选定附件。

[远程桌面](https://ca-x.github.io/minghub-web/#rainremote)单独授权。两台电脑在鸣台「插件管理」安装或更新并启用 RainRemote 2.1.0，每次控制都需要被控方确认。无需开启 Ming Agent。

## 终端看板

在「网络与设备」切换到看板，按网络、系统或在线状态筛选设备，按负载排序。下图使用演示数据。真实指标需要支持上报的桌面客户端主动开启设备信息或实时负载上报。最近一小时的样本保存在服务端内存中，重启后清空。

![终端看板：CPU、内存、磁盘、网络速率和设备列表](public/board.webp)

## 授权与反馈

鸣枢、鸣台和 ming-cli 的软件代码适用 [GNU GPLv3](https://www.gnu.org/licenses/gpl-3.0.html)。付费实例授权与支持服务不限制许可证赋予的复制、修改和再分发权。EasyTier 内核适用 [GNU LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html)。[查看许可说明及对应源码询问方式](https://ca-x.github.io/minghub-web/#license)。

免费版支持 50 台已批准设备，专业版支持 200 台，旗舰版不限设备数。同一实例内，一台机器加入多个网络只计一次。[查看当前售价与续费价格](https://ca-x.github.io/minghub-web/#plans)。

[提交问题](https://github.com/ca-x/minghub-web/issues/new)时请附上两端版本、操作系统、部署方式和复现步骤。公开截图和日志前，请遮盖接入链接、二维码、密钥、密码和授权文件内容。

## 国内镜像发布

- 稳定版以 `ghcr.io/ca-x/minghub:X.Y.Z` 为准。发布完成后将同一摘要的完整镜像（linux/amd64 linux/arm64）同步至 `docker.cnb.cool/dot-me/ca-x/minghub:X.Y.Z`，不修改 `latest`。同版摘要冲突或权限错误直接停止。
- 在 GitHub 组织允许本仓库读取 Actions secret `CNB_TOKEN`，仅授予指定 CNB 仓库镜像读写权限，并允许公开匿名拉取。同步不依赖私有源码凭据。上传后先匿名核对摘要、架构并实际拉取，再刷新 Pages；官网构建还会重新核对，不通过则隐藏国内地址。
- 失败时无需重发二进制，在 main 上重新运行 `gh workflow run cnb.yml -R ca-x/minghub-web --ref main -f version=0.3.76`（替换为已发布的目标版本）。本地匿名检查：`bash .github/ci/cnb.sh verify 0.3.76`。仅在 Linux amd64 使用已固定校验值的 regctl。
