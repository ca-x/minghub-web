---
name: minghub-plugin-v2
description: Use when a developer asks about MingHub 鸣枢 or Ming 鸣台 V2 plugins, plugin.json, native transfer providers, launcher distribution, UI surfaces, LocalSend events, RainRemote remote desktop, Neko Terminal 小橘终端 handoff, authorization, or stale plugin settings.
---

# 鸣枢 / 鸣台插件 V2 速查

V2 only。插件提供能力和状态，宿主管理界面入口、授权、进程与文件选择。独立会话窗口只能由审核过的原生进程创建。

| 类型 | 入口与边界 |
|---|---|
| 社区 | GitHub 仓库根 `minghub-plugin.json`，只含 `schema:2,type:"launcher",title,url,target`；HTTPS 外链，Topic `minghub-plugin` 加一个 `minghub-server/client/both` 对应标签。没有第三方原生分发通道。 |
| 官方原生 | 内置引导版本或已验签的发行索引 + 平台包 SHA-256 + 清单核对；仅有效 tier 2/3。服务端另需部署指定的系统管理员。本机按 Hub 和账号隔离，不能借用托管实例。 |

`plugin.json` 必填 `schema:2,id,name,version,summary:{zh,en},platforms,runtime:"rutis",license:"official",adapter,target,execution,management,capabilities,settings,ui`。本机传输为 `transfer/client/host/["local"]`；能力依次为 `device.discovery,transfer.send,transfer.receive`。`settings` 为 `{schema:2,control:"transfer",label:[中,英],hint:[中,英]}`。可执行文件的 `--manifest`、`--settings` 仅向 stdout 输出相应 JSON，不启动网络。

新清单用 [Panel API 1](https://github.com/ca-x/minghub-web/blob/main/PANEL-V2.md) 的 `ui.panel` 描述页面，非敏感配置用 `saveFields` + `revision` 保存。纯面板插件可用 `panel.read` 和可选的 `panel.action`，用户确认后才执行声明的动作。不要把插件 ID 写入客户端页面分支，也不要修改已发行清单。按[签名发布说明](https://github.com/ca-x/minghub-web/blob/main/PLUGIN-SIGNING.md)独立发行兼容版本，验证切换失败与回退保留配置。

`ui.schema=2`，`icon` 用宿主 `network/monitor/server/layers/droplet/terminal`；传输插件的 `ui.surfaces` 绑定 `settings:transfer-options,targets:device-list,inbox:receive-card,progress:transfer-status`。组件定义动作，不允许注入 JS、URL、路径或自造组件。

## 远程设备能直接加按钮吗？

不能只看设备在线。参照 [RainRemote 清单](https://ca-x.github.io/minghub-web/schemas/desktop-v2.example.json)：`remote-desktop/client/host/["local"]`，只允许 `settings:desktop-options`、`remote:peer-action`、`session:native-window`。窗口属于已固定摘要的进程，不接受脚本或 WebView。

- 双端 tier 2/3；`sync` 仅送本机隧道 IPv4。Hub 校验同网络归属与在线状态，临时证书目录最长 15 秒。必须再经虚拟 TCP 53481 双向 TLS 探测，节点 ID、IP、控制或共享能力一致才显示；只传 `ticket` 打开，不传地址、密钥或命令。
- RainRemote 2.1.0 的 `sync` 响应在 `targets` 旁返回 `ttlMs`（最短剩余票期，最多 12 秒，不能延长目录租约）。票据只用一次；过期、重复目标或迟到结果不能恢复入口。双方协商 `CAPABILITY_HEARTBEAT_ECHO` 后显示 RTT，连续 5 秒没有确认进展要释放输入并断开。测试单向阻塞、静止画面与旧端基础心跳。
- 控制需随机/固定密钥和逐次确认；共享只读。测旧票据、错 IP、锁屏、禁用和租约失效，预期拒绝操作并撤下入口。不要自动重连控制会话。仅 tier 3 可优先硬解，验证实际解码器与软件回退。
- Windows x64：宿主优先复用兼容的 GStreamer MSVC x86_64，否则用户点安装才下载私有运行库，来源和 SHA-256 由宿主固定。不要让清单提供 URL、脚本或 DLL。测试 `status` 零下载、`runtimePercent`、`cancelInstall` 清理、损坏拒绝、带 `revision` 修复、禁用保留与卸载清理。

## 小橘终端是否也要声明独立窗口？

不需要。[Neko Terminal 2.0.1 清单示例](https://ca-x.github.io/minghub-web/schemas/terminal-v2.example.json) 的 `id` 是 `neko-terminal`，仅限 Linux x64 / arm64。`terminal-handoff/client/host/["local"]`，`capabilities` 仅 `["terminal.handoff"]`，`settings` 为 `{"schema":2,"control":"none"}`。`ui.icon` 为 `terminal`，`ui.surfaces` 仅 `{"remote":"peer-action"}`。示例不表示已上架，核对官方目录与宿主支持。

- 鸣台 0.1.46+ 支持 Linux 绿色版：两个应用分别注册 `ming://`、`neoko-terminal://`，在插件卡片核对路径与 SHA-256 后显式信任，接收端也须支持信任绿色版鸣台。移动或更新后重新核对；URI 关联本身不代表信任。鸣台验证本机应用与隧道；鸣枢和目标需已有设备授权。同网在线节点的身份、虚拟 IP 与有效的临时终端发现记录一致，才在「远程设备」或「对等节点」显示入口。
- 用户点击后，交接前再验证，只向本机应用提供一次路由提示。小橘终端独立认证和配对。不是共享服务或任意 Shell；不要传命令、登录凭证、配对密钥或终端内容。
- 测试未注册或被替换的应用、过期记录、目标变化、切网、退出账号和禁用：拒绝旧操作，不自动重放。发现和打开应用都不代表已获会话权限。

## 例：本机收到请求

```text
宿主 → 子进程 stdin（每行 JSON）
{"schema":2,"op":"start","dir":"/tmp/receive","alias":"Desk","routes":[],"autoAccept":false}
子进程 → stdout（状态补丁）
{"ready":true,"devices":[],"offer":{"id":"r","sender":"Phone","name":"note.txt","count":1,"size":4,"text":true}}
鸣台 UI → 本机桥（不是子进程命令）
pluginEvents {id:"localsend",cursor:"",dir:"",name:"Desk",routes:[]} → {instance:"i",cursor:"c",ready:true,offer:…}
pluginTransfer {id:"localsend",instance:"i",op:"accept",request:"r"}
宿主 → stdin（拒绝用 decline）
{"op":"accept","request":"r"}
```

下一次订阅携带 `cursor:"c"`。返回完整快照；`closed` 撤下界面。`send` 传 `peer` 加 `text` 或本机已暂存 `digest`，不能由 UI 指定文件路径。

| 常见误解 | 实际语义 |
|---|---|
| 已排队或超时就是送达或失败 | `queued` 仅入队；`unknown` 先与接收方核实，不自动重发。 |
| 禁用仅隐藏按钮 | 停监听和订阅，移除设置与设备，保留身份、配置和已收文件。重启生成新 `instance`，旧动作无效。 |
| 回滚可覆盖配置 | `save` 带 `revision`，冲突重读；禁读 V1 包、目录和配置。回滚前停写，只恢复相同版本的完整备份。 |

[双语规范](https://github.com/ca-x/minghub-web/blob/main/PLUGINS.md) · [原生示例](https://ca-x.github.io/minghub-web/schemas/plugin-v2.example.json) · [Schema](https://ca-x.github.io/minghub-web/schemas/plugin-v2.schema.json)
