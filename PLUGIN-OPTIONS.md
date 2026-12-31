# 插件选项协议 · Options v1

管理传输仍使用 schema 2，选项能力与启动快照独立使用 schema 1。鸣枢 0.3.80、鸣台 0.2.0 支持 Panel API 1；鸣枢 0.3.81、鸣台 0.2.1 起增加 Panel API 2。没有选项是合法状态。版本要求只针对扩展功能，不限制旧鸣台登录、入网和心跳。

## 分发边界（强制）

| 改动 | 交付物 | 生效条件 |
| --- | --- | --- |
| 鸣台桌面页面、交互逻辑 | 签名 `.nshpkg`，仅 JS/TSX 编译产物 `bundle.js`、`bundle.nshc` | 匹配已安装插件版本和宿主 API；只能调用已安装宿主提供的能力 |
| 鸣枢管理页面 | 签名插件清单 `ui.panel.web` | 由管理台解释已有节点，不加载 `.nshpkg` |
| 独立插件工作进程 | 对应操作系统和架构的独立可执行文件 | 由插件管理器校验并启动，沿用已有适配器协议；不是 NSH 模块 |
| 鸣台 `ext/` Rust crate、`nshm`、新增原生桥接或权限 | 重新编译并发布鸣台 | 用户升级应用；服务端 Rust 变更同理需升级鸣枢 |

`.nshpkg` 不得携带或替换 Rust、动态库或工作进程。页面不能自行下载并运行原生代码。页面始终与**插件发行版本**匹配，不要求复用的工作进程与页面版本一致。只改页面也必须发布新插件版本，不能覆盖旧附件。

## 一个插件，多种组件

市场按 `id` 展示一条记录。`target: both` 表示两端都能安装，**不会自动安装到另一端**。鸣台本机、鸣枢服务端与托管实例的安装状态、选定版本、配置、身份、授权和卸载独立；服务端看得到的客户端专用条目只供浏览。

```json
{
  "api": 2,
  "components": {
    "schema": 1,
    "worker": {"runtime": "process", "protocol": "ming.plugin.v2", "version": "2.3.0"},
    "ui": {"runtime": "nsh", "api": "1.0"}
  },
  "blocks": [],
  "web": [{"kind":"text","label":["监听状态","Listener status"]}]
}
```

- 示例是双端插件的 `ui.panel`，`web` 只供有 `server` 管理权的端使用；服务端和托管进程不安装桌面 UI。`components` 至少有 `worker` 或 `ui`，未知组件或属性不执行。`ui` 要求 `local`。扩展 ID 使用 `app.minghub.ming.ext.<id>`，插件 ID 为小写字母开头的字母数字串，保留 `wol` 和 `nekoterminal`，历史 `neko-terminal` 映射为 `nekoterminal`。`build = major × 1000000 + minor × 1000 + patch`，必须大于零，major 小于 1000000，minor、patch 小于 1000。
- 同版本 Worker 由本次构建。仅改客户端页面时，`target: client` 可明确引用同 ID、较早版本的已签名原始 Worker，不能链式引用。除展示名、摘要、版本和面板布局外，权限、平台、协议、配置字段等必须保持不变。校验原始附件摘要与原版 `--manifest`，不能借用其他 ID 的程序。只带 UI 的插件使用 `adapter: panel`、`runtime: nsh`、`execution: host`、`capabilities: ["panel.read"]`。两种情况的索引 `assets` 都为空对象。
- 交互桌面先校验必需的进程制品，再试装签名页面。`Installing` 且 `activationPending: true` 时，`revision` 是一次性回执标识，不是配置修订号。宿主仅接受同会话、同 ID、同版本和未过期标识的 `acceptPage` / `rejectPage`。确认页面注册后才提交所选版本；失败、取消、重启或超时（120 秒）不选择候选版本。NSH 防降级规则仍有效，若拒绝旧包则不切换版本。
- **部分发布**：索引已更新但页面尚未发布时，不把缺少必需页面的安装标为完成。待页面发布后可重试，不匹配其他版本的页面，不重放保存或启动操作。验收须分别核对签名索引、所需平台制品、页面签名及版本。

## 发现与打开

接口：部署指定的管理员调用 `POST /v1/plugins/v2`，沿用现有身份、授权和安装范围。以下分别是请求体，不是 JSON 数组或批处理：

```jsonl
{"schema":2,"id":"registry","op":"check"}
{"schema":2,"id":"registry","op":"list"}
{"schema":2,"id":"wol","op":"status"}
{"schema":2,"id":"wol","op":"readOptions"}
```

1. `check` 启动索引刷新；`list` 获取已验证的候选版本和检查状态。检查中仍可返回旧目录。展示目录和第三方链接不授予安装或执行权限。
2. `status` 是 UI 的一次完整读取。仅使用当前已安装、启用、获授权插件返回的 `version`、`revision`、`panel`、`values`、`options`。例：`"options":{"schema":1,"page":true,"fields":false}`。`page` 表示非空 `ui.panel.web`，`fields` 表示非空 `ui.panel.fields`。两者皆否、缺失或未知 schema 不显示「插件选项」。不按名称、市场最新版或旧的 settings 插槽猜测。插件生命周期入口与选项分离。
3. 展开时在同一快照中渲染 `panel.web` 和/或字段，实时数据由状态轮询提供。禁止把新版本清单拼到旧版本配置上。`readOptions` 是独立的配置回读，不触发安装收尾、执行插件或外部调用；它不返回实时设备列表和运行状态。返回 `schema,id,version,revision,options,panel,settings,values`。管理端的 `settings` 可含发包设备选择；不把该身份发给工作进程。

## 页面与能力

服务器插件用签名清单中的 `ui.panel.web` 定义布局、字段、文案、条件和操作，例如：

```json
[{"kind":"section","label":["监听设置","Listener"],"children":[
  {"kind":"field","key":"port","label":["端口","Port"]},
  {"kind":"button","op":"save","label":["保存","Save"]}
]}]
```

- 仅 `management` 包含 `server` 可声明。紧凑 UTF-8 JSON ≤ 8192 字节；Web 渲染最多 96 个节点、6 层子级，禁止嵌套 `repeat`。容器 `section/details/row/fields/repeat`，叶节点 `text/value/field/button/copy/login/feedback`。中英文标签顺序为 `[zh,en]`。未知节点或非法结构不执行；不能下发 HTML、脚本、任意 URL、RPC 参数或本地命令。操作由适配器能力和服务端再次约束。
- 新增普通配置使用 [Panel 字段](PANEL-V2.md)：同时声明 `fields` 与 `blocks` 中的 `form`。宿主校验类型、范围、可见条件和字段归属。只有受支持的非敏感标量可以持久化，禁止在默认值或文案中放凭据。
- 鸣台桌面页面由插件 `extension/App.tsx` 交付为匹配插件发行版本、宿主 ID 和 API 的签名 `.nshpkg`。加载失败可重试，不执行另一版本的页面。托管只读摘要来自 `panel.managed`。权限确认、文件选择及生命周期在宿主。签名扩展与宿主共享运行时，不是沙箱。
- 只改布局、文案、既有动作或支持的字段，发布新的插件版本即可；新增原生权限、适配器或不兼容 API 需要宿主实现。不要替换已发布的同版本附件。

## 写入、回读和恢复

```json
{"schema":2,"id":"example","op":"saveFields","revision":"首次编辑时读取的值","values":{"title":"Office"}}
```

- `saveFields` 只传变更字段；专用端口、代理等仍走 `save`。以管理范围和插件 ID 为写入边界。宿主单写者校验 `revision`、完整配置与能力，临时文件同步后原子替换 `options.json`，Unix 再同步父目录。`revision` 是不透明相等令牌，不是可排序时钟；升级、回退和重装都不得重用旧草稿。插件不能作为第二写者。
- 成功表示保存了配置，不表示外部服务已连接。`restartRequired` 需要停止后重新启动，端口等按适配器的 reconnect 或 nextSend 时机生效。超时、断线或保存后启动失败，写入结果可能未知：先 `readOptions` 对比版本、修订和目标字段，不能盲重放。409 时重新读取，保留用户草稿供明确取舍，禁止自动换成新 revision 重发。唤醒、授权等外部操作不能从配置回读推断已经执行，不能自动重放。
- 升级先核验新制品再切换版本，切换失败检查 `status` 的实际版本与 `updateFailed`。回退恢复旧代码，不倒退已保存数据。退役字段留给回退，不向当前进程暴露。配置损坏停止读取而非以默认值覆盖；停写后从同一安装的可信备份恢复并核对版本和字段。卸载默认删除实例目录。传入布尔值 `keepSettings: true` 仅保留普通偏好（如 LocalSend 名称），重装生成新的修订号。身份、设备指派、自动接收以及 Drive 的目录、地址和写权限不保留，需重新授权。

## 插件读取

服务端启动已验证工作进程时注入 `MING_PLUGIN_OPTIONS`，内容仅 `schema:1,id,version,revision,settings,values`。`settings` 是适配器允许的端口或代理设置，`values` 只投影该版本声明的字段。无账号凭据、授权关系表或宿主私有配置。字段另沿用 `MING_PLUGIN_SETTINGS`。**这是启动快照，不是实时订阅**；不要把环境转发给无关子进程或写入日志。原生进程仍需受信任，这个契约不提供 OS 隔离。

```rust
let snapshot = ming_plugin_sdk::options("wol", env!("CARGO_PKG_VERSION"))?;
```

无宿主上下文返回 `None`，版本、ID、schema 不匹配或数据损坏返回错误。新增可选属性可忽略；改变既有字段语义必须另定版本，不以静默转换覆盖旧数据。
