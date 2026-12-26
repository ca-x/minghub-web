> 历史文档，仅适用于 V1 宿主。新版见 [V2 规范](PLUGINS.md)。

# 鸣枢插件规范 v1 · MingHub plugins

适用于鸣枢 **0.3.55+**、鸣台 GUI **0.1.29+**。`target` 决定在哪里安装，`execution` 决定谁执行，`management` 决定谁改设置。这三项不互相推导。

| 插件 | 安装位置 | 管理方式 | 实际执行 |
| --- | --- | --- | --- |
| Wake-on-LAN | `server`，只装在鸣枢 | `server`，鸣枢选择发包鸣台 | `ming-agent`，鸣枢生成包，选中的鸣台在本地广播。鸣台只读，不需安装 |
| Tailscale | `both`，两端可独立安装 | `server` 鸣枢本机、`local` 鸣台个人实例、`managed` 鸣枢下发 | `host`，每个实例是独立的 tsnet 节点。托管与个人节点可并存 |
| Rayfish | `both`，仅 Linux x64 / arm64 普通用户 | `server` 鸣枢本机、`local` 鸣台个人实例，不支持托管 | `host`，独立 Rootless 节点，不是 EasyTier 中继 |
| 社区快捷插件 | `server`、`client` 或 `both` | 当前浏览器或鸣台本机 | 用户主动打开外部 HTTPS 链接，不运行仓库代码 |

## 官方插件：安装与运行

官方插件需要有效的专业版或旗舰版，社区快捷插件不限套餐。服务端官方插件由鸣枢系统管理员管理，工作区管理员不具备此权限。

- **懒猫 0.3.56 起**：设置向导中的「插件管理账号」留空即可。系统管理员改过登录名也能管理插件。要锁定账号才填写「个人设置 → 账号」里的登录名，不是昵称或微服账号。填写后若再改名，请同步更新向导或清空该项并应用设置。
- **Linux / Docker**：设置 `MINGHUB_PLUGIN_OWNER=管理员登录名`，或从 0.3.56 起使用 `MINGHUB_PLUGIN_OWNER=@admin` 跟随系统管理员。未设置或留空时关闭服务端插件管理。更改后重启进程，Docker 需确认 Compose 已映射该变量并重建容器。

请通过 HTTPS 使用控制台；反向代理不要记录请求体、认证头和登录链接。下载与校验需要能访问 GitHub Releases。支持 Linux x64/arm64、macOS arm64、Windows x64 的相应宿主。移动端只提供内置 WOL 代理和社区快捷插件，不启动外部程序。

- **下载代理**：在「插件管理 → 下载代理」填入 `http://proxy.example:7890`、`socks5://127.0.0.1:1080`（本地解析）或 `socks5h://proxy.example:1080`（代理解析）。也支持 HTTPS 正向代理。必须带端口，不支持凭据、路径、查询串。Docker 内的 `127.0.0.1` 是容器本身。留空恢复默认网络。保存后从下一次官方二进制下载起生效，GitHub Release 和备用 API 均走同一代理，失败不绕行，仍验证 HTTPS 和固定 SHA-256。不会代理市场列表、第三方链接、登录、组网、唤醒或应用更新。
- **WOL**：用同一系统管理员账号登录目标局域网内的鸣台，保持应用运行。在鸣枢「插件管理 → 已安装 → Wake-on-LAN」保存在线鸣台和 UDP 9 或 7，输入目标有线网卡 MAC 发送。无需开放公网广播端口。换机或清空应用数据后要重新选择。发送成功只表示本机套接字接受了数据，不代表已经开机。
- **Tailscale**：不用装系统客户端或自建协调服务；需访问 Tailscale 官方服务。点击连接，在浏览器登录，或使用一次性输入的 Auth Key。鸣枢默认 UDP 41641，鸣台默认 0（自动），手动 1024–65535，懒猫仅 41641–41644。保存后重连生效；容器与防火墙请按需映射选中的 UDP 端口。不接管系统 DNS、路由或 EasyTier。可选 `MINGHUB_TAILNET_PORT` 将鸣枢回环地址上指定的 TCP 服务映射到 Tailnet TCP 11010（默认值 0 不开放）；请先限制 Tailnet ACL 和服务自身权限。鸣台临时入口只绑定本机回环地址，同机其他用户也可能访问。
- **Rayfish 0.1.0**：需升级至包含对应插件支持的宿主，旧宿主不能仅靠刷新目录启用。插件内置双语设置页，启动后用邀请码或房间 ID 加入已有网络。认证 SOCKS5 和可选 HTTP 仅监听回环地址，用户名 `ray`，每次启动后在主机私有插件目录读取 `rayfish/state/proxy-password`。使用 SOCKS5h 将 `主机.网络.ray` 交给 Rayfish 解析。最多 16 条本机 TCP 转发（如 `18080=nas.home.ray:80`），转发无需认证，同机其他用户可访问。不修改系统路由、DNS，不启用 TUN 或出口节点。邀请码不存入选项。
- **Tailscale 0.2.2**：识别当前 Tailnet 启用的 MagicDNS 完整域名，按节点快照匹配，不回退公网 DNS。需对应新版宿主；原节点身份和配置保留。
- **下发 Tailscale**：在鸣枢安装后，选择一台或多台同账号在线的桌面鸣台。下次同步会自动下载安装并启动托管节点；首次登录由使用者在各自鸣台完成，不分发密钥。鸣台只读展示托管状态和设备。撤回或服务端禁用后，鸣台下次同步停止托管实例，保留其本地身份；不影响个人节点。网络不可达时无法承诺瞬时撤回，需要立即吊销时请从 Tailscale 管理台移除设备。

## 市场与信任边界

[官方目录](public/plugins.json) · [目录 Schema](public/schemas/plugins-v1.schema.json) · [配置 Schema](public/schemas/options-v1.schema.json)

官方条目必须来自官网清单或随版本内置的快照。`schema: 1`、唯一小写 `id`、`name`、三段数字 `version`、双语 `summary`、`target`、`management`、`execution`、`runtime: rutis`、`capabilities`、`settings`。能力是说明，不是授权令牌。宿主只运行自己支持、已锁定版本及 SHA-256 的官方二进制。远端描述更新不能改变下载地址、能力、命令、配置字段或执行版本。

维护者先发布 `plugin-{id}-v{version}` 到本仓库 Releases，含受支持平台的二进制附件（Rayfish 两个，其余四个）、`SHA256SUMS`、`NOTICES.txt` 和 `settings.json`，核对资产摘要，再更新目录和宿主固定值。Rust Rutis 在独立进程内管理生命周期，`--settings` 输出同一设置描述，Rayfish 页面布局、文案、字段、状态和操作由本地已校验的插件通过 `--settings` 提供，宿主只用受限原生控件渲染，不加载远程 JS、HTML 或动态库。WOL 子进程 stdin 读 6 字节单播 MAC，stdout 写 102 字节标准包。Tailscale 使用私有目录、宿主角色、服务端口及 UDP 端口启动，按行收发 JSON（status、ping、logout，个人客户端另支持 bridge）。这是官方内部协议，不是通用第三方可执行 ABI。

### 提交社区插件 / List a community plugin

所有版本均可使用。公开、非归档、非 fork GitHub 仓库添加 Topic `minghub-plugin`，以及且仅一个 `minghub-server`、`minghub-client` 或 `minghub-both`。市场按星标搜索前 100 个候选，索引可能延迟。仓库描述和 README 请写明用途、第三方站点与隐私政策。官方身份不能由标签、作者名或清单自授。

在默认分支根目录提交 [`minghub-plugin.json`](public/schemas/launcher-v1.example.json)，按 [Launcher Schema](public/schemas/launcher-v1.schema.json) 校验。`target` 须与 Topic 对应。文件控制在 4 KiB 内，HTTPS 域名之后须有 `/`，不含凭证、脚本、令牌或附加字段。例如：

```json
{"schema":1,"type":"launcher","title":"Network guide","target":"both","url":"https://example.org/guide/"}
```

安装只保存经校验的标题、目标、仓库、网址和启用状态，最多 100 条。浏览器按站点路径和登录名保存；鸣台按应用本机保存。不是服务端共享配置，不同步、不自动下载更新。清除本地数据即移除。打开外链不会提供鸣枢令牌，请自行核对目标。Community launchers work on all editions. Listing is not an endorsement or permission to run native code.

## 官方插件的配置、恢复与删除

单机、单写者，使用支持文件锁、同目录原子替换的私有本地文件系统；不支持多副本共享目录。无需修改既有业务数据库。下列数据分别管理：

| 数据 | 权威位置 / 恢复行为 |
| --- | --- |
| 鸣枢选项、发包偏好、托管分配 | 工作目录 `.ming-plugins/<SHA-256(目录键)>/<id>/options.json`，容器工作目录 `/data`。懒猫向导留空和 `@admin` 模式都沿用 0.3.55 的 `admin` 目录键，改登录名不影响配置和节点身份。指定登录名时以该名称为键，切换目录不自动迁移数据 |
| 鸣台官方插件选项 | 系统本地数据目录 `ming/plugins/<SHA-256(API 基址 + NUL + 账号)>/{local,managed}/tailscale/options.json`，Rayfish 为 `local/rayfish/options.json`。管理来源和账号分开 |
| 下载代理 | 鸣枢与桌面鸣台各自账号目录根下的 `downloads.json`，与 `options.json` 同样采用文件锁、修订号和原子替换。首次未设置用空修订号，清空也创建新修订。鸣台个人和托管下载共用本机设置，鸣枢不向设备分发代理；卸载单个插件不删除它。参见 [Schema](public/schemas/downloads-v1.schema.json) |
| 身份 | tsnet 自己持久化节点身份，和选项分文件。Auth Key 仅启动时传给本机子进程，不放进选项或命令行。鸣台用本机 Storage 保留随机发包标识，鸣枢只保存其作用域摘要 |
| 临时信息 | 登录链接、探测、在线灯、连接、WOL 包、回执只在运行时使用，重启不回放。审计记录操作意图，不代表执行成功 |

每个 `options.json` 是完整快照：`schema=1`、`revision`（不透明 UUID）、`enabled`、`port`、`agent`（WOL 发包标识或空串）、`assigned`（仅鸣枢 Tailscale，标识到设备名，最多 128 项）。仅 Rayfish 另含 `proxy`（可空的 HTTP 端口 `http` 与 TCP 转发数组 `forwards`），`port` 为 SOCKS5，所有本机监听端口须在 1024–65535 且互不重复，由宿主和插件校验。安装、禁用与连接是不同状态。配置更新携带读取时的修订号，校验后整份写入临时文件、同步文件并原子替换，Unix 另同步目录。保存成功只确认本机选项已提交，不保证远端已经应用。超时先重读；修订冲突（HTTP 409）刷新再确认，禁止自动覆盖。重装分配新修订号。未知版本、额外字段、非法端口或损坏快照拒绝加载，不静默重置。新版本须提供明确的迁移与回滚办法。

鸣台约每 5 秒同步一次，在线记录约 16 秒过期。分配是持久期望状态，重连后重新核对；安装失败延迟重试。WOL 是不可重放的临时指令，只允许选中的在线实例领取一次，16 秒内匹配任务与实例的回执有效，最多保留约一分钟。丢包或丢回执显示未知，不切换设备、不自动重发。鸣台仅允许固定广播地址、标准包与端口 7/9。

禁用保留设置和身份；断开不等于注销；卸载删除当前安装目录，不清除其他实例、历史备份或外部授权。降级后可停止和卸载。需要彻底撤销时先注销或在管理台移除，再撤回分配并清理各端目录。备份前停机，分别加密备份业务库与插件目录。恢复时保留私有权限（Unix 目录 0700），确保原节点不再运行，核对负责人、授权、发包设备和分配后再联网。不要并行启动复制的身份；仅恢复业务库不会恢复插件设置，旧备份可能带回已经撤回的分配。

验证：`uv run --with jsonschema python tests/plugins.py`。生产切换前另核对发行附件、宿主固定摘要和各插件自带的设置描述。
