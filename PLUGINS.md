# 鸣枢 / 鸣台插件协议 V2

[English](PLUGINS.en.md) · [V1 历史文档](PLUGINS.v1.md) · [原生清单](public/schemas/plugin-v2.schema.json) · [LocalSend 示例](public/schemas/plugin-v2.example.json) · [开发 Skill](public/skills/minghub-plugin-v2/SKILL.md)

**V2 是不兼容升级。** 先停用旧实例、备份，再升级两端并重新安装。V2 不读取 V1 包、配置、快捷方式或目录，也不会替你删除旧数据。V2 要求鸣枢 0.3.66+ 和鸣台 0.1.42+，新增插件可能需要更新的宿主。清单示例不代表已上架，[V2 目录](public/plugins-v2.json) 只用于展示。支持[面板协议](PANEL-V2.md)和[签名索引](PLUGIN-SIGNING.md)的宿主可独立更新兼容插件，保留 V2 配置和身份。新增宿主能力仍需升级宿主。

## 插件有界面，谁来画？

插件声明自己要占用的界面位置、组件、图标和双语文案，提供数据并处理动作。**鸣台或鸣枢负责渲染**，统一主题、语言、键盘操作、系统文件选择和授权提示。安装包不带能在页面内执行的 JS、HTML、动态库或任意原生控件。清单不是权限凭证，市场不能改写操作或渲染器。

例如 LocalSend 启用后，即使没选鸣枢网络，也可以打开「发送文件」，在原有目标中看到带图标的 `Tablet · LocalSend · 10.8.0.1`。来件会显示全局确认卡，无需停留在插件页；关掉插件后仅留管理卡，设备、收件、进度和自动接收开关一起撤下。文件沿用鸣台本机接收目录；**自动接收单独设置、默认关闭**，不把鸣枢账号的信任传给附近的陌生设备。

## 两种接入方式

- **社区快捷插件**：在 GitHub 公开仓库添加 Topic `minghub-plugin`，再恰选一个 `minghub-client`、`minghub-server`、`minghub-both`。默认分支根目录存放 [minghub-plugin.json 示例](public/schemas/launcher-v2.example.json)，不超过 4 KiB，按 [Launcher Schema](public/schemas/launcher-v2.schema.json) 校验。只允许 `schema:2`、`type:"launcher"`、`title`、`url`（无凭证的 HTTPS 域名，含 `/`）、`target`（与 Topic 对应）。用户主动打开外部链接。不能发原生包、增加 UI 插槽、访问账号、文件或设备。
- **官方原生插件**：宿主根据内置引导版本或已验签的发行索引核对清单、平台和包摘要。需要有效专业版或旗舰版（tier 2/3），但购买并不授权任意代码。鸣枢端还需部署方通过 `MINGHUB_PLUGIN_OWNER` 指定系统管理员；工作区管理员不够。桌面本机按 Hub 与账号隔离，托管另有目录和生命周期。手机不是本机原生插件宿主；WOL 的发包代理是鸣台内置能力。

## 原生清单与权限

`plugin.json` 必填：`schema:2`、`id`（小写字母开头，后接小写字母、数字或连字符，最长 52）、`name`、`version`（三段数字）、`summary:{zh,en}`、`runtime:"rutis"`、`license:"official"`、`platforms`、`adapter`、`target`、`management`、`execution`、`capabilities`、`settings` 和 `ui`。平台为 `linux-x64`、`linux-arm64`、`macos-arm64`、`windows-x64` 的非空子集；`proxy` 和 `terminal-handoff` 仅限 Linux。以下是允许的组合，数组按表内顺序写，不能拼接多个适配器的权限。

| adapter / 实例 | target / management | execution | capabilities | settings.control / ui.surfaces.settings |
|---|---|---|---|---|
| transfer / LocalSend | client / local | host | device.discovery, transfer.send, transfer.receive | transfer / transfer-options |
| remote-desktop / RainRemote | client / local | host | device.discovery, desktop.control, desktop.host, desktop.share | desktop / desktop-options |
| terminal-handoff / 小橘终端 | client / local | host | terminal.handoff | none / 无设置入口 |
| tailnet / Tailscale | both / server, local, managed | host | tailnet.node, tcp.forward | udpPort / tailnet-node |
| magic-packet / WOL | server / server | ming-agent | wol.broadcast | udpPort / wake-form |
| proxy / Rayfish | both / server, local | host | rayfish.rootless, tcp.forward | page / proxy-page |
| panel / 本地数据 | client / local | host | panel.read, panel.action (可选) | panel / panel |

`settings.schema` 和 `ui.schema` 均为 `2`。`ui.icon` 只取宿主资源 `network`、`monitor`、`server`、`layers`、`droplet`、`terminal`、`puzzle`。`ui.surfaces` 是位置到组件的**固定绑定**。未知组件、额外字段、错配的权限和 V1 清单均应拒绝，而不是部分启用。

| 位置 → 宿主组件 | 数据及交互边界 |
|---|---|
| settings → transfer-options | 双语 `label` / `hint` 均为 `[中文, English]`；用 `saveFields` 与 `revision` 保存 `alias` 和 `autoAccept`，旧版仅用 `save` 保存 `autoAccept` |
| targets → device-list | 已就绪的 `devices[{id,name,ip,secure}]`；图标、协议和地址，HTTP 标未加密。只向本次选择的设备 `send` |
| inbox → receive-card | `offer` 按请求 ID `accept` / `decline`；`inbox` 文本可复制，按条目 ID `dismiss`，不删除文件；`receiving` 可 `cancelReceive` |
| progress → transfer-status | `sending`、`sent`、`total`；可 `cancel`，不承诺收回已送达内容 |
| settings → tailnet-node | 节点、UDP 端口（重连生效）、登录、探测、断开、注销；服务端可分配/撤回，桌面托管只读，不下发 Auth Key |
| settings → wake-form | 仅服务端选择在线鸣台、UDP 7/9 和单播 MAC。鸣台仅广播标准 102 字节包；回执不是开机证明 |
| settings → proxy-page | Linux 本机端口、最多 16 条 TCP 转发、邀请码和同伴状态；仅 `save/connect/disconnect/join`。口令不存配置 |
| remote → peer-action | 只对符合条件的节点显示操作。RainRemote 打开自己的窗口，小橘终端交给独立的本机应用（支持绿色版）；两者独立校验 |

transfer 必须同时声明表中前四个位置。另一款相同能力的插件可以复用整组组件；新交互需先扩充 Schema、宿主渲染器、动作校验和测试，不能由插件自行下发事件处理代码。其他适配器使用各自的进程协议，不适用 transfer 的命令。

## 远程桌面：独立可信窗口

[RainRemote 清单](public/schemas/desktop-v2.example.json) 的 `remote-desktop` 固定三个位置：`settings:desktop-options` 打开窗口，`remote:peer-action` 在 SSH/RDP 旁显示水滴，`session:native-window` 由**固定摘要的插件进程**绘制，不是 WebView，不向鸣台注入代码或传递控制密钥。

1. 双端需启用插件、有效专业/旗舰版及未锁定的交互桌面。`pluginDesktop {id,op:"sync",addresses,english}` 里的地址只能是**本机**隧道 IPv4，不是扫描目标。Hub 经 HTTPS（或本机回环）校验账号、注册凭据归属、成员和在线状态，只在同一虚拟网络交换临时证书。目录租期最长 15 秒，目录记录本身不授权连接。
2. 虚拟网络 TCP 53481 双向 TLS 证书探测通过后，只给在线且 ID **和** IP 均匹配、支持 `control` 或 `share` 的节点显示入口。`pluginDesktop {id,op:"open",ticket}` 使用临时票据，省略 `ticket` 打开设置。不能提交目标地址、密钥或命令。探测失败、过期或停用后撤下入口，不影响 SSH/RDP。
3. 控制默认关闭，需随机或固定密钥及本机逐次确认。主动共享始终只读。关窗、锁屏、禁用或失去租约结束会话。密钥、输入和画面不经 Hub。仅旗舰版可优先硬解，失败回退软件。硬解还取决于驱动与编解码器。
4. Windows x64 上，鸣台先复用默认目录中兼容的 GStreamer MSVC x86_64 运行库。缺少时，点击「安装」才会从 [GStreamer 官方 PyPI 包](https://pypi.org/project/gstreamer-bundle/1.28.10/) 下载并校验所需组件（含 H.264 与 VC++ 运行库），仅供此插件使用。通常下载 8.2 MiB，代理不支持分段时约 104 MiB。无需安装 Python 或 SDK，不需要管理员权限，不修改系统 PATH。可取消、重试；失败时检查插件下载代理，或将 [MSVC x86_64 完整运行库](https://gstreamer.freedesktop.org/download/) 安装到默认目录。禁用保留缓存，卸载删除私有副本，不动系统安装。依赖来源和 SHA-256 由宿主固定，清单不能提供下载地址或脚本。`status` 不触发下载；`Installing` 时可返回 `runtimePercent`，`cancelInstall` 取消，已安装实例修复须带 `revision`。

**2.1.0 升级**：两端升级至鸣台 0.1.48 后，各自在插件市场安装并启用新版。水滴有效期随探测刷新，成功探测后最长 12 秒。`sync` 顶层可选 `ttlMs` 是整份列表中最短的剩余有效时间，不能延长目录租约。请求控制或主动分享时消费一次票据，失败后重新选择。双方都支持 [RainRemote 0.2.0](https://github.com/lib-x/rainremote/releases/tag/v0.2.0) 时显示双向心跳和实测 RTT，旧端显示基础心跳。收不到对端心跳，或双向模式下发出的心跳连续 5 秒未获确认，将断开并释放输入。静止画面不算掉线。恢复后不自动重连或重放同意。

**2.2.0** 使用 RainRemote SDK 0.3.1，按画面确认耗时动态调节在途帧数（最多 4 帧），显示端仍在绘制后确认。控制授权不变。

## 小橘终端：从节点打开本机应用

[Neko Terminal 2.0.1 清单示例](public/schemas/terminal-v2.example.json) 的 `id` 为 `neko-terminal`。`terminal-handoff` 仅声明 `terminal.handoff`，平台必须同时列出 `linux-x64` 和 `linux-arm64`。`ui.icon` 固定为 `terminal`，`ui.surfaces` 只有 `{"remote":"peer-action"}`。`settings` 固定为 `{"schema":2,"control":"none"}`，没有设置页或插件会话窗口。

1. **本机准备。** 需要鸣台 0.1.46+、鸣枢 0.3.68+ 和有效的专业版或旗舰版。在鸣台「插件」安装并启用[小橘终端 2.0.1](https://github.com/ca-x/minghub-web/releases/tag/plugin-neko-terminal-v2.0.1)。升级不会自动安装插件；从 2.0.0 升级也要手动安装 2.0.1。插件不代装应用，也不在鸣枢或对端开启共享。
   - **Linux 绿色版**：分别完整解压两个应用。用同一普通用户在鸣台「设置 → 通用」中注册 `ming://`，在小橘终端中注册 `neoko-terminal://`。在插件卡片点「检查关联」，对照可信来源核对程序路径和 SHA-256 后再确认。信任只保存在本机当前账号下，可在原处撤销，并非发行者验签。移动后先修复关联；移动或更新后重新核对。
   - **双向确认**：使用[小橘终端原生版 0.1.0](https://github.com/ca-x/lazycat-neko-webshell/releases/tag/neko-terminal-v0.1.0)（Linux x86_64）时，在「终端设置 → 鸣台联动 → 检查鸣台身份」核对解压后的 `ming` 路径和 SHA-256，再确认信任。两边核对的都是可执行文件，不是压缩包。旧版 Relay 客户端不是这个接收端。
2. **显示入口。** 鸣枢须已授权目标设备，并能在同一虚拟网络中临时发现它的终端。仅设备在线还不够：只有节点身份和虚拟 IP 都与未过期的发现记录匹配，才在鸣台「远程设备」或「对等节点」显示入口。
3. **用户点击后**，鸣台在交接前再次核对授权、网络、目标和接收应用，只向经验证的本机小橘终端传递一次非敏感的路由提示。禁用、切换账号或网络、记录过期时，旧操作失效，不自动重试。清单不能指定命令、地址或凭证。

**发现不等于授权访问会话。** 小橘终端独立完成身份验证和配对。鸣台不传递登录凭证、配对密钥或终端内容，也不提供任意 Shell 执行能力。

## 传输协议：两条边界

**鸣台 UI → 本机桥**：`pluginEvents {id,cursor:"",name,dir,routes}` 首次读取完整快照，后续带上次 `cursor` 长等，最多约 18 秒，无变化可返回同一游标。`instance` 每次启动更换；游标是快照标识，不是可重放的日志位置。`closed` 撤下运行界面。`pluginTransfer {id,instance,op,...}` 只接受当前实例的动作。`send` 带 `peer` 和 `text` 或已暂存文件的 `digest`，不能传源路径；宿主校验选中文件摘要并保留临时副本到结束。`accept/decline` 带 `request`，`dismiss` 带 `item`。

**宿主 ↔ transfer 子进程**：独立私有工作目录，UTF-8 JSON Lines，stdout 只写[状态补丁](public/schemas/transfer-patch-v2.schema.json)，诊断写 stderr。宿主逐行校验，空对象、未知字段或类型错误都会终止订阅，不渲染半条数据。首行必须是 `start`。示例按时间顺序，`>` 为 stdin、`<` 为 stdout，前缀不在线上传输。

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

- `configure(autoAccept)`、`routes(routes)` 更新运行参数；修改目录或别名会重启，先完成在途传输。`send(peer,text)` 或 `send(peer,path,name,size)` 中的绝对临时路径仅由宿主生成。支持 `decline`、`cancel`、`cancelReceive`、`stop`。EOF 也应退出并释放监听。
- 补丁按顶层字段替换，省略表示保持，`null` 清除可空状态，数组整体替换。除上例外有 `devices`、文件条目 `{id,sender,name,size}`、`receiving:{done,size}`、`sending:waiting|sending|done|rejected|unknown|failed|null`、`sent`、`total`（字节）。子进程不能设置 `instance/cursor`。队列有界，最多 16 条待处理命令、单条输出至多 1 MiB；慢消费者获取最新状态，不逐帧回放。
- `queued` 仅表示入队。超时或断连不证明发送失败；`unknown` 要先向接收方确认。不要自动重放发送、唤醒或确认。LocalSend 直接对等传输，不经 Hub 转发；TCP/UDP 53317 需放行。局域网靠组播宣告；不转发组播的虚拟网络由鸣台提供至多 64 个已知 IPv4 路由，探测后主动注册，不扫描整个网段。网络隔离、非默认端口或防火墙可能阻止发现。设备名不是认证身份。

## 授权、配置与恢复

1. 鸣枢管理接口 `POST /api/v1/plugins/v2`，代理同步 `POST /api/v1/ming/plugin-sync/v2`，请求带 `schema:2`。`v1` 为 Hub API 命名空间。管理请求例如 `{"schema":2,"id":"wol","op":"status"}`。桌面本机操作不通过此管理接口。有效授权租期 `pluginLeaseSeconds` 不超过 30 秒，也不超过上游租约和套餐剩余时间；过期停用运行实例，不能离线无限续用。清理操作仍允许。
2. 安装、启用和就绪是不同状态。禁用停止进程与订阅，保留身份和配置；卸载清除该实例，不删已收文件、其他实例和远端授权。断开不等于注销。删除前按需在上游撤权。
3. 鸣枢 `.ming-plugins/v2/<scope>/`，鸣台本地数据目录 `ming/plugins/v2/<scope>/{local,managed}/`。每实例的 [options.json](public/schemas/options-v2.schema.json) 为完整快照。账号级 [downloads.json](public/schemas/downloads-v2.schema.json) 独立，桌面两种模式共享。下载代理仅作用于官方包，显式代理失败不回退直连。
4. 单写者、文件锁、临时文件同步后原子替换。`save` 带上次读取的 `revision`（不透明 UUID），冲突（HTTP 409）重读再确认，超时先查状态。禁止静默覆盖或重置损坏快照。运行快照和待确认消息不持久化。备份或回滚前停写，分别保护数据库与各端私有目录，仅恢复同版本完整备份，核实账号、授权和分配，不同时运行同一身份的副本。

## 验证、发行与 Skill

`--manifest`、`--settings` 分别向 stdout 输出完整清单和设置 JSON，不启动网络。proxy 的清单仅含页面描述符，详细受限页面在 `settings.json`。按平台核对二进制、清单、设置、`SHA256SUMS`、`NOTICES.txt` 后才可发行 `plugin-{id}-v{version}`。签名工作流核实实际附件后，将资产编号、摘要与清单追加到签名索引并同步[目录](public/plugins-v2.json)（[Schema](public/schemas/plugins-v2.schema.json)）。没有可信平台包时 `Unreleased`，刷新目录无法绕过安装检查。

运行 `uv run --with jsonschema python tests/plugins.py` 做离线契约检查。另需验证授权过期、端口占用、拒绝、重复文件名、旧实例动作、禁用清理，以及真实异机双向发现与收发。将 [SKILL.md](public/skills/minghub-plugin-v2/SKILL.md) 保存到 `~/.codex/skills/minghub-plugin-v2/SKILL.md` 后即可使用 `$minghub-plugin-v2`。
