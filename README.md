# CorbieKT 的 FFXIV / Dalamud 插件目录

这是 **CorbieKT 制作与修改的 FF14 插件的总目录和固定插件源**，不是插件源码仓库。
每个插件仍保存在自己的独立仓库中，本仓库只负责：

- 用 README 列出插件目录；
- 汇总各插件仓库发布的信息，生成 Dalamud 使用的 `pluginmaster.json`；
- 定时检查各插件仓库的更新并提交新的聚合 feed。

插件源码、构建产物、版本发布记录都留在各自的独立仓库里。

## Dalamud 固定插件源（长期不变）

把下面这个地址添加到 XIVLauncher / Dalamud 的自定义插件仓库即可：

```text
https://raw.githubusercontent.com/CorbieKT/ffxiv-plugins/main/pluginmaster.json
```

以后新增插件、升级版本、修复问题，都只更新本仓库的 `pluginmaster.json` 内容，
**这个地址本身不会改变**。只需要在游戏里刷新/检查插件更新。

> 请勿重命名 `CorbieKT/ffxiv-plugins`、默认分支 `main` 或根目录的 `pluginmaster.json`。
> 三者任一发生改变，Dalamud 中填写的固定地址就会失效。

## 当前收录的插件

| 插件 | 简介 | 独立源码仓库 | 当前版本 |
| --- | --- | --- | --- |
| **Lazy Market Companion（自动上架与调价）简体中文增强版** | 自动上架、布告板最低价匹配、自动调价；含保护名单、AR 多角色空闲背包自动补入等本地增强 | [CorbieKT/LazyMarketCompanion-zh-CN](https://github.com/CorbieKT/LazyMarketCompanion-zh-CN) | v0.2.8.34 |

以后新增插件时，在上表追加一行，并在 `plugins.json` 中登记该插件的独立仓库。

## 在游戏内安装与更新

### 首次添加插件源

1. 在游戏中输入 `/xlplugins` 打开 Dalamud 插件安装器。
2. 打开设置，找到 **自定义插件仓库 / Custom Plugin Repositories**。
3. 添加上面的固定地址：

   ```text
   https://raw.githubusercontent.com/CorbieKT/ffxiv-plugins/main/pluginmaster.json
   ```

4. 保存并刷新插件列表。
5. 在列表里找到需要的插件（例如 **Lazy Market Companion（自动上架与调价）**）并安装。
6. 安装后按提示重载插件或重启游戏，在聊天栏输入 `/lmc` 打开 Lazy Market Companion 主窗口。

### 以后更新

1. 插件作者在对应插件的独立仓库中发布新版本（更新该仓库的 `pluginmaster.json` 并上传新的 GitHub Release 资产）。
2. 本目录仓库的 GitHub Actions 定时（每半小时）拉取并重新生成聚合 feed；也可以在 Actions 页面手动运行 **Sync Dalamud plugin feed**。
3. Dalamud 检查到 feed 中该插件的 `AssemblyVersion` 更高后，会从该插件自己仓库的 Release 下载更新。
4. 游戏内刷新插件列表 / 按提示重载插件即可，**不需要更换或重新添加本目录的固定地址**。

> 从旧版单插件仓库迁移时：如果之前在 Dalamud 中只添加过
> `https://raw.githubusercontent.com/CorbieKT/LazyMarketCompanion-zh-CN/main/pluginmaster.json`，
> 请把该旧地址替换为上面的总目录地址。Lazy Market Companion 的 `RepoUrl` 仍指向它自己的独立仓库，
> 通常可以继续接收更新；如果插件列表中出现重复或无法识别，卸载旧的 LMC 后从总目录源重新安装一次即可。

## 目录仓库的结构

```text
ffxiv-plugins/
├── README.md                        # 插件目录与使用说明（本文件）
├── plugins.json                     # 需要聚合的独立插件仓库清单
├── pluginmaster.json                # 自动生成的聚合 feed（Dalamud 读取的文件）
├── .github/
│   ├── workflows/sync-feed.yml      # 定时 / 手动 / 配置变更时自动同步
│   └── last-sync.txt                # 最近一次心跳时间（防止定时任务被停用）
├── tools/
│   ├── sync-feed.py                 # 拉取、校验并生成聚合 feed
│   ├── touch-heartbeat.py           # 按需刷新心跳时间
│   └── test_sync_feed.py            # 离线测试
└── ...
```

每个插件仓库的约定：

```text
LazyMarketCompanion-zh-CN/           # 插件自己的独立仓库
├── src/LazyMarketCompanion/         # 插件源码
├── tests/                           # 插件测试
├── pluginmaster.json                # 单条目的插件自身 feed（RepoUrl = 本插件仓库）
├── CHANGELOG.md / README.md
└── ...                              # 构建脚本、许可证、资源等
```

## 更新已有插件（维护者流程）

以某个独立插件仓库为例：

1. 在该插件仓库修改源码并提升版本号（`Version`、`AssemblyVersion`、`FileVersion` 与包内 manifest 保持一致；版本号只能递增）。
2. 更新该插件仓库的 `CHANGELOG.md`、manifest `Changelog` 和根目录单条目 `pluginmaster.json`：
   - `AssemblyVersion` 写新版本；
   - `DownloadLinkInstall` 与 `DownloadLinkUpdate` 指向该插件仓库新版本的 GitHub Release 资产；
   - 其余字段保持 Dalamud 可识别（`InternalName` 不变，`RepoUrl` 是该插件自己的仓库）。
3. 构建并上传新的 GitHub Release 资产（建议 tag 使用 `<InternalName>-v<版本>`，文件名保持固定）。
4. 提交并推送该插件仓库。
5. 本目录仓库会自动同步；如需立即生效，到本目录仓库的 Actions 手动运行 **Sync Dalamud plugin feed**，或本地运行 `python tools/sync-feed.py`。

同步后，Dalamud 下次刷新时发现版本号增大即可游戏内更新。
旧 Release 资产不要删除：仍在使用旧版本的用户可能需要它，且下载链接应保持可访问。

## 新增插件（维护者流程）

1. 为插件新建**独立仓库**（不要把新插件源码放进本目录仓库）。
2. 该插件使用唯一的 `InternalName`，并在自己仓库根目录维护单条目 `pluginmaster.json`：
   - `RepoUrl` 指向该插件仓库本身；
   - `DownloadLinkInstall` / `DownloadLinkUpdate` 指向该插件仓库的 Release 资产；
   - `AssemblyVersion` 为其当前版本。
3. 构建并发布该插件仓库的 GitHub Release，上传 zip 资产。
4. 在本目录仓库的 `plugins.json` 追加该插件仓库：

   ```json
   {
     "repository": "CorbieKT/<新插件仓库名>",
     "branch": "main",
     "feed_path": "pluginmaster.json"
   }
   ```

5. 在本文件“当前收录的插件”表格追加一行。
6. 提交并推送本目录仓库，或手动触发同步工作流。之后新的固定 feed 自动包含该插件，Dalamud 不需要重新添加地址。

`tools/sync-feed.py` 会校验并拒绝以下情况：

- `Repository` 不是 `Owner/Repo` 格式，或同一仓库被重复登记；
- 插件 feed 不是非空 JSON 数组；
- 缺少 `Author`、`Name`、`InternalName`、`AssemblyVersion`、`RepoUrl`、`DownloadLinkInstall`、`DownloadLinkUpdate`、`DalamudApiLevel` 等必需字段；
- 两个不同插件仓库使用了相同的 `InternalName`；
- 插件条目的 `RepoUrl` 不是该条目所属的独立仓库；
- 下载链接不是该独立仓库自己的 GitHub Release zip 资产。

## 本地运行

需要 Python 3.10+（GitHub Actions 使用 3.12），不依赖第三方包：

```powershell
python tools/sync-feed.py
python tools/sync-feed.py --check
python -m unittest discover -s tools -p "test_*.py"
```

`--check` 只校验 `pluginmaster.json` 是否已与各插件仓库同步，不修改文件。
如果某个插件仓库无法访问、feed 缺失或校验失败，同步脚本会报错并退出；此时不会写入半成品 feed，避免把目录里的插件意外移除。

## 安全边界

- 本仓库只保存目录、同步工具和聚合后的 `pluginmaster.json`，不包含任何游戏安装目录中的文件。
- 本仓库不会修改游戏的 `installedPlugins`、`pluginConfigs` 或 `devPlugins`，所有安装与更新都由用户在 Dalamud 内确认。
- 下载地址和图标来自各插件仓库自己的 GitHub Release / 仓库文件；所有插件仓库都必须公开可访问。
- 本仓库的 GitHub Actions 只更新聚合后的 `pluginmaster.json`；为了让 GitHub 的定时任务保持启用，每至少 20 天会刷新一次 `.github/last-sync.txt` 时间戳（不会写入其他内容，也不会改动任何插件仓库或游戏文件）。
