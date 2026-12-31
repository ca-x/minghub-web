# 官方插件签名发布

[发布工作流](.github/workflows/plugins.yml)只在 `ca-x/minghub-web` 的 `main` 上运行。默认 `publish=false` 仅检查私有源码 `main` 的指定提交和构建矩阵，不上传插件、不发版、不签发布索引。正式发布还要核对私有标签 `plugin-<id>-vX.Y.Z` 的完整提交 SHA。不要为发版公开源码仓库。

## 上线前配置

- `plugin-source` 环境只允许 `main`，`PLUGIN_DEPLOY_KEY` 是私有插件仓库的只读部署密钥。此环境没有签名私钥。
- **单独创建并保护 `plugin-signing` 环境**：部署分支规则只允许 `branch: main`，不允许 tag。自动发布不设每次审批，只在正式发版访问此环境。仅在这个环境设置 `PLUGIN_INDEX_SIGNING_KEY`，内容为与 [PEM 公钥](plugin-index-v1.pub) 配对的 Ed25519 私钥 PEM 原文，不做二次 Base64。不要把它放在仓库级或组织级 secret、变量、工作区、缓存或 artifact 中。工作流不创建环境或修改环境规则。
- 将公钥与宿主 `crates/ming-plugins/plugin-index-v1.pub` 的 32 字节十六进制公钥核对后，连同 [空索引](public/plugin-index-v1.json) 一起纳入版本控制。空种子只在首次引导时离线签一次；发布工作流不能重建、清空或换钥。**不要补签旧版本**，它们仍使用宿主内置清单与摘要。
- 保护发布脚本、工作流、公钥和 `main` 历史，禁止强推。仓库策略须允许发布和索引 job 使用 `contents: write`、索引提交快进到 `main`，以及后续 job 用 `actions: write` 派发 `pages.yml`。建议开启 GitHub Release 不可变保护。

## 数据与信任边界

宿主读取 `main/public/plugin-index-v1.json`，不是从 [展示目录](public/plugins-v2.json) 获取执行权限。外层只有 `payload`（字符串）和 `signature`（64 字节签名的 128 位小写十六进制表示）。签名输入是解码后的 `payload` 的 UTF-8 原始字节：紧凑 JSON，不转义中文，无 BOM、缩进或结尾换行；不是外层 JSON，也不是预哈希。空种子的输入为 `{"schema":1,"releases":[]}`。

`releases` 每条只有 `manifest`（完整的 V2 `plugin.json`，包括 `ui.panel`）和 `assets`。构建新 Worker 时每个声明平台恰好一个 `{"id":正整数,"sha256":"64 位小写十六进制"}`；`id` 是 GitHub **附件** ID，不是 Release ID。[Panel API 2](PLUGIN-OPTIONS.md) 的纯页面或复用旧 Worker 版本使用 `assets: {}`，仅发布元数据，不生成新进程附件。没有 URL、命令、下载令牌或额外运行参数。索引文件最多 4 MiB、2048 条记录，目录最多 200 个插件。同一 ID 必须保持适配器不变，版本按三段数字严格递增。

1. `check-index` 用公钥验签、确认展示目录与各插件最新签名记录一致并运行离线测试。仅正式发版时，独立只读任务 `verify-signing` 从环境密钥导出公钥做比对，失败则阻止发布附件。`manifest` 和 `build` 在独立 runner 核对私有提交、清单、平台矩阵和各平台本次构建二进制的 `--manifest`、`--settings`。清单原文件 SHA-256 作为 job 输出传递。
2. `publish` 只处理构建文件，先核对旧索引和版本，再暂存草稿，不更改 Latest。二进制名为 `plugin-<id>-vX.Y.Z-<platform>`，仅 `windows-x64` 加 `.exe`；每个文件非空且不超过 64 MiB。另发布 `plugin.json`、`settings.json`、`NOTICES.txt`、`SHA256SUMS`。校验和按清单平台顺序，每行是小写摘要、两个空格、完整文件名、LF，只列二进制。逐项比对 GitHub 的上传状态、大小和 `sha256:` 摘要后，把所有文件名、ID、大小和摘要的联合 SHA-256 传给签名 job。
3. 发布成功后自动排队执行 `sign-index`，不监听任意手工上传的 Release。此 job 只检出官网，检查脚本、公钥和工作流与派发时一致。`prepare` 只接受已发布、非预发布、同标签且附件集合完全一致的 Release。按 ID 从固定仓库回读每个附件，复核大小、字节摘要、`SHA256SUMS`、私有清单摘要及下载前后的联合摘要。下载内容只当数据，不解压、不执行，不加载私有仓库代码或构建 artifact。
4. 在此 job 中仅签名 step 获得私钥，直接通过标准输入交给系统 OpenSSL `pkeyutl -sign -rawin`。Python 从不读取发布私钥。`finish` 再用公钥验签，确认旧记录是完整前缀且仅追加一条，再把最新清单按 ID 更新到展示目录。两文件在**同一提交**快进推送。最后显式派发 `pages.yml`（`GITHUB_TOKEN` 推送不能依赖普通 push 触发器）。

5. 有桌面 UI 的插件另行派发 `extensions.yml`。对照已签名的同 ID、同版本完整清单，从私有标签打包 JS/TSX，验签后发布 `extension-<id>-vX.Y.Z`。独立附件不是第二个市场条目；必须确认页面发布成功。

## 失败恢复

优先在**原工作流**重跑失败的 job，复用原提交、构建产物和摘要，不要重新生成私有标签或覆盖已发附件。构建 artifact 保留 5 天。

- 草稿中断：仅对目标官网提交相同、已有附件逐字节匹配的草稿补传缺失文件。已发布时只核对、不重传。未知状态、额外附件、缺失摘要或内容变化均中止，先人工核查；不同的构建产物需要新版本，不能用 `--clobber`。
- 不同插件可并行构建。签名任务共用一个并发组（`queue: max`，最多 100 个等待任务），依次读取最新 `main`，验证派发时和前一次索引历史。其他无关提交抢先落地时自动重试快进推送；目录、签名工具或工作流变化不会自动合并。若附件已发但签名或推送失败，重跑 `sign-index`，不覆盖附件、不强推。
- 版本、完整清单和所有平台的签名资产完全相同则跳过签名和提交，不会把展示目录降级。相同版本但清单、附件 ID 或摘要变化必须拒绝。若只剩页面部署失败，重跑 `pages` 或在 `main` 上单独重跑网站部署。

## 离线验证

Linux，Python 3.11+ 与 OpenSSL 3+；测试只在临时目录生成临时密钥和模拟 GitHub 记录，既不访问 GitHub，也不改动公开目录。

```sh
python3 -I scripts/plugin-index.py verify
python3 -IB tests/test_plugin_index.py -v
# actionlint 1.7.12 尚未识别 GitHub Actions 的 queue: max
actionlint -ignore '^unexpected key "queue" for "concurrency" section' .github/workflows/plugins.yml
```

需要比对先前留存的可信索引时，给 `verify` 加 `--previous <旧索引文件>`。两份签名及历史前缀必须同时通过。
