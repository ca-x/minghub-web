# V2 插件面板 · Panel API 1

[选项发现与快照协议 · Options v1](PLUGIN-OPTIONS.md)

[清单 Schema](public/schemas/plugin-v2.schema.json) · [配置快照 Schema](public/schemas/options-v2.schema.json) · [原有适配器](PLUGINS.md) · [签名与发布](PLUGIN-SIGNING.md)

新版本把界面描述放在 `ui.panel`，宿主只渲染已知组件。原有六类适配器已发行的清单可以没有 `panel`；不要修改历史附件。新清单必须提供面板。兼容的升级可以独立发行，不必替换宿主内置的引导版本或包摘要。更新以宿主支持的协议、签名索引和发行包校验为准，公开目录、示例和 Schema 都不授予执行权限。

## 最小交互示例

以下为示意清单，不是已发行插件。`panel` 适配器使用新的插件 ID，只支持客户端本地实例。只读插件使用 `["panel.read"]`；需要触发插件动作时才使用 `["panel.read","panel.action"]`。

```json
{
  "schema": 2, "id": "count-demo", "name": "Counter", "version": "1.0.0",
  "summary": {"zh": "显示任务数量。", "en": "Show the task count."},
  "runtime": "rutis", "license": "official", "platforms": ["linux-x64"],
  "adapter": "panel", "target": "client", "management": ["local"], "execution": "host",
  "capabilities": ["panel.read", "panel.action"],
  "settings": {"schema": 2, "control": "panel"},
  "ui": {
    "schema": 2, "icon": "puzzle", "surfaces": {"settings": "panel"},
    "panel": {
      "api": 1,
      "fields": [
        {"key": "showTotal", "type": "switch", "label": ["显示总数", "Show total"], "default": true, "restartRequired": true}
      ],
      "blocks": [
        {"kind": "form", "keys": ["showTotal"]},
        {"kind": "metric", "source": "total", "label": ["任务数", "Tasks"], "when": {"key": "showTotal", "equals": true}},
        {"kind": "command", "action": "refresh", "label": ["刷新", "Refresh"], "confirm": ["重新统计任务？", "Recount tasks?"]}
      ]
    }
  }
}
```

## 面板结构

- `api`（1 或 2）和 `blocks` 必填。API 2 必须带 [components 声明](PLUGIN-OPTIONS.md)，API 1 不允许 `components`。`blocks` 和可选的只读 `managed` 各最多 32 项，允许空数组。`fields` 最多 24 项；如有 `tabs`，提供 1–6 个 `{key,label}`。可选文案为 `intro`、`disableNote` 和 `removeNote`。整个面板的紧凑 UTF-8 JSON 不超过 64 KiB。
- 面板文案（包括 `label`、`hint`、`placeholder`、`confirm`）一律是 `[中文, English]`，每种语言 1–512 个字符，不允许纯空白、控制字符或双向文本控制符。`key`、`source`、`action` 等标识符匹配 `^[a-z][a-zA-Z0-9_]{0,39}$`；保留 `constructor`、`prototype`、`authKey`、`code`、`revision`、`op`、`id`。
- Block 可带 `tab`（指向已声明的页签）或 `when: {key,equals}`（字段值严格匹配时显示）。所有页签都要使用。字段也可带 `when`，只能引用前面已声明的字段。`equals` 必须是对应字段可以接受的值，不做字符串与数值转换。
- `managed` 只展示信息，不接受 `tab`、`when`、表单、动作或密钥输入。通用只读组件为 `heading`、`note`、`metric`、`progress`、`list`、`table`。

| 通用 Block `kind` | 内容 |
| --- | --- |
| `heading` / `note` | 必填 `label`。仅 `note` 可带 `tone`: `info`、`warning`、`error` 或 `success`。 |
| `form` | `keys` 省略表示全部字段，否则指定非空字段列表。可拆成多个表单，每个字段恰好出现一次。 |
| `metric` / `progress` | 必填 `label`、数据键 `source`。仅 `metric` 可用 `copy: true` 允许复制显示值。 |
| `list` / `table` | 必填 `label`、`source`、`columns`，列为 1–6 个 `{key,label}`。 |
| `command` | **仅 `panel` 适配器且有 `panel.action`**。必填 `label`、唯一动作键 `action` 和双语确认问题 `confirm`。动作键不是命令行、脚本、地址或路径。 |

原有适配器继续使用各自的 `surfaces` 和图标。下表只列专用组件，不能在不同适配器之间混用。

| 适配器 | `icon` | `blocks` 专用组件 | `managed` 专用组件 |
| --- | --- | --- | --- |
| `tailnet` | `layers` | `login`、`copy`、`secret`、`port`、`actions`、`peers` | `login`、`copy`、不带 `actions` 的 `peers` |
| `magic-packet` | `monitor` | — | `delivery` |
| `proxy` | `server` | `sections` | — |
| `transfer` | `network` | `service` | — |
| `remote-desktop` | `droplet` | `open` | — |
| `terminal-handoff` | `terminal` | `association` | — |

## 字段与持久化

字段需要 `type`、唯一 `key`、`label`、`default`、布尔值 `restartRequired`。可选 `hint`、`placeholder`（开关除外）、`required` 和 `when`。默认值也要满足字段约束。`transfer` 的 `alias` 和 `autoAccept` 有专用绑定，不能用作通用字段。

| 类型 | 约束 |
| --- | --- |
| `text` / `textarea` | `maxLength` 分别为 1–256 / 1–2048，值首尾不留空白；多行仅使用 LF。`required: true` 时不能为空。 |
| `number` | 必填有符号 32 位整数 `min` 与 `max`，默认值为区间内整数，含端点。 |
| `select` | `options` 为 2–32 个 `{value,label}`；`value` 为唯一的非空字符串，至多 64 个字符。默认值必须是其中一项。 |
| `switch` | 布尔值，不接受 `0` / `1`。 |

`options.json` 仍是带 `revision` 的完整 V2 快照。四项新增属性均可省略：`version` 和 `previous` 为当前和上一版本的 `X.Y.Z`；`transfer_alias` 是传输实例的非空设备名（最多 64 字符，需同时有 `auto_accept`），留空时省略；`values` 为至多 24 个非敏感字段的键值表，值限字符串、布尔或有符号 32 位整数，不存放口令或嵌套对象。

`required: true` 只用于文本字段，只有 `transfer.autoAccept` 使用 `restartRequired: false`。UI 用 `saveFields` 提交 `revision` 和变更的 `values`，冲突时重读确认。启动插件时，宿主把已声明字段的有效值和默认值作为 JSON 对象放入 `MING_PLUGIN_SETTINGS`（UTF-8 至多 24 KiB）。不要把凭据放入字段或快照。修改字段应保留键名和类型，确保回退后仍可读。

## `panel` 适配器：读取与执行

这里只描述 `adapter: "panel"`，其他适配器沿用各自的进程协议。安装和状态轮询不会调用 `--panel`。在有有效授权且已启用时，用户点「刷新数据」，UI 向本机宿主发送 `readPanel`，包含 `id` 与当前 `revision`。宿主为每次请求启动一次已校验的插件，参数固定为 `--panel`。插件从 stdin 读取一行 UTF-8 JSON，向 stdout 返回一个 JSON 对象并成功退出。以下两组请求均为独立进程，`>`、`<` 表示方向，不是报文内容。

```text
> {"schema":1,"op":"snapshot"}
< {"schema":1,"data":{"total":12}}
> {"schema":1,"op":"action","action":"refresh"}
< {"schema":1,"data":{"total":15}}
```

- 宿主返回 `panelData` 和一次性 `snapshot`。用户确认 `command` 后，UI 发送 `panelAction`，携带 `id`、`revision`、`snapshot` 与动作键 `action`。宿主检查权限、可见性和版本，动作必须在清单声明，不能携带命令行或脚本。插件不能自行提供布局或发起下一个动作。
- `data` 最多 48 个数据键。值为布尔值、数字、无控制字符且最多 512 字符的字符串，或最多 500 行的对象数组。每行至多 12 个标量列，不接受嵌套对象。键与列名遵循面板标识符约束。返回的是完整快照，不是增量。
- 单次调用超时 4 秒，stdout 至多 128 KiB。发起调用即消耗旧快照，超时并不表示操作未执行；不要自动重放，应先刷新状态。原生插件是经审核的独立程序，**不是 OS 沙箱**。

## 版本与检查

发行时使用新 `X.Y.Z` 版本、不可变包和新的签名记录。宿主只接受兼容的权限、平台及面板 API；刷新目录不自动切换版本。切换前校验摘要和 `--manifest`，失败保留原版本。回退与更新均保留配置和身份，不会回滚已产生的业务数据。

离线检查：`uv run --with jsonschema python -B tests/test_panels.py` 和 `uv run --with jsonschema python -B tests/plugins.py`。Schema 检查结构及适配器权限；键的唯一性、引用关系、动态范围、选项成员和表单覆盖还须由发行校验器和宿主检查。
