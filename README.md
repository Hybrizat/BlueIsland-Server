# BlueIsland-Server

Minecraft **1.21.1** / **NeoForge 21.1.219** 的服务端模组同步包。

- **玩家安装与使用页面**：<https://hybrizat.github.io/BlueIsland-Server/>（推荐直接发给玩家）
- 本 README 主要面向维护者与仓库使用者；玩家安装流程以上面的页面为准。

- 玩家只需要一个 Prism Launcher 实例：**每次点启动都会自动检查并更新模组**，不需要 Git，也不需要手动下载/对比版本。
- 维护者只需维护一个 Git 仓库里的 packwiz 清单：**mods 文件夹里的 jar 不进入 Git**。
- 服务端和客户端读取同一份清单，模组版本被精确固定到服务器正在用的 jar。
- 清单之外的客户端自加模组不会被安装器删除。
- 录像、投影等客户端专用辅助模组可以通过 `tools/exclude-mods.txt` 从玩家清单中排除。

同步清单地址：

```
https://hybrizat.github.io/BlueIsland-Server/pack.toml
```

当前清单基于 **2026-12-15 22:30** 导出的服务端模组压缩包生成：213 个 jar，自动跳过 1 个旧版本重复（车万女仆：万法皆通的 1.7.0，保留 1.8.1），得到 **212 个唯一模组**。来源优先级为 Modrinth → CurseForge → GitHub Release：187 个按 SHA-512 在 Modrinth 精确匹配，22 个通过 CurseForge 指纹匹配，剩余 3 个放在本仓库的 `mods` Release 中（明细见 `tools/last-build.json`）。

---

## 玩家：一键更新

### 0. 准备

1. 安装 [Prism Launcher](https://prismlauncher.org/download/)（Windows 下下载安装包或 portable zip 均可）。
2. 确保电脑有 **Java 21**（Prism 首次启动时会提示选择 Java）。
3. 准备好服务器要求的账号登录信息。

### 1. 首次导入（只需一次）

下载实例模板：

- GitHub Release：<https://github.com/Hybrizat/BlueIsland-Server/releases/download/mods/BlueIsland-Server-prism.zip>
- GitHub Pages：<https://hybrizat.github.io/BlueIsland-Server/template/BlueIsland-Server-prism.zip>

在 Prism 中：

1. 点击 **Add Instance**（添加实例）→ 左侧选择 **Import**（导入）。
2. 点击 **Browse**，选择刚下载的 `BlueIsland-Server-prism.zip`；或者直接粘贴上面的下载链接。
3. 确认后 Prism 会创建名为 **BlueIsland-Server** 的实例，并自动配置 Minecraft 1.21.1 + NeoForge 21.1.219。

### 2. 日常使用

登录账号后，**直接点 Launch（启动）**。

启动前，Prism 自动运行：

```
java -jar packwiz-installer-bootstrap.jar --bootstrap-no-update \
     --bootstrap-main-jar packwiz-installer.jar -s client \
     https://hybrizat.github.io/BlueIsland-Server/pack.toml
```

它会：

- 对比本地文件和清单哈希，只下载新增或变化的模组；
- 清单里已经移除或换了文件名的旧模组会被自动删除；
- 下载完成后自动启动游戏。

**不需要手动检查版本，不需要每次重新导入模板。** 服务端更新后，你下次启动客户端就会自动对齐（前提是维护者已经推送新清单）。

### 3. 自己添加的客户端模组

安装器只管理清单中明确列出的文件，所以：

- 你自己放进 `mods/`、且不在清单里的客户端模组（小地图、光影、UI、音效等）**不会被删除或覆盖**；
- 你可以按正常方式在 Prism 里安装这些模组；
- 但**不要**放一个与清单中模组同 modId、不同版本的 jar。安装器不认识这个手工 jar，两边同时存在时 NeoForge 可能报重复 mod；需要换版本时请等维护者更新清单；
- 服务端强制要求的模组不能自行替换版本，否则会进不去服务器。

### 4. 从旧模板迁移

如果你之前导入过旧的 `rail-modpack` 模板实例，旧页面地址 `https://hybrizat.github.io/rail-modpack/pack.toml` 现在已经 **404**。二选一：

- **推荐**：下载新的 `BlueIsland-Server-prism.zip`，重新导入一个全新实例。最干净，但会重新下载模组。
- **保留现有实例**（自己加的客户端模组和配置都还在）：Prism → 右键实例 → **Edit** → **Settings** → **Custom Commands**，把 **Pre-launch command** 里的地址替换成 `https://hybrizat.github.io/BlueIsland-Server/pack.toml`，然后启动。安装器会按新清单更新受管文件，清单外的模组不动。

### 5. 注意事项

- **首次请用模板新建实例**。如果你以前的实例 `mods/` 里已经手工放过旧 jar，安装器不会认领这些文件，旧版本可能残留。用全新模板最稳。
- 在 Prism 里直接“禁用”一个受管模组不会生效：下次启动会被重新下载。若确实需要可选模组，需要维护者在清单里标记 `optional`。
- 不要在 Prism 里升级 Minecraft 或 NeoForge 小版本；本包按 21.1.219 固定。服务端更换 MC/加载器时，维护者会发布新模板。
- 第一次启动会下载约 600 MB 模组，视网络情况需要几分钟；之后只下载差异文件。
- 本包目前只同步模组，不同步 `config/` 和资源包；客户端自己的配置不会被动。

---

## 维护者：发布新的模组列表

更新流程就是“把服务器 mods 同步到清单仓库”，不需要手工编辑 `.pw.toml`。

### 环境

- Python 3.11+（用到标准库 `tomllib`）
- [GitHub CLI](https://cli.github.com/)：`gh auth login` 登录有本仓库写权限的账号
- CurseForge API key：从 <https://console.curseforge.com/> 免费申请，配置为本机环境变量 `CURSEFORGE_API_KEY`。没有 key 时脚本会跳过 CurseForge 回退，仍然可以只靠 Modrinth + GitHub Release 构建。
- 当前服务器导出的 `mods` 文件夹

### 更新

```powershell
# 把服务器 mods 作为基准，重建清单；Modrinth 找不到的先查 CurseForge，仍未匹配的才上传到 Release
python tools/build_pack.py --mods-dir "D:\minecraft-server\mods" --upload-assets

# 校验 pack.toml → index.toml → 元数据 的哈希链
python tools/verify_pack.py

git add -A
git commit -m "update mods from server"
git push
```

说明：

- 脚本会按 jar 的 SHA-512 在 Modrinth 精确查询；如果能匹配到完全相同的文件，就使用 Modrinth CDN 的固定版本元数据。
- Modrinth 匹配不到的 jar 会按 CurseForge 指纹（对原始 jar 去掉 `TAB/LF/CR/空格` 后做 MurmurHash2）查询 CurseForge API。匹配成功后还会用 SHA-1 校验文件内容，并检查该文件是否存在 `downloadUrl`：存在才写成 `mode = "metadata:curseforge"`，由 packwiz-installer 在玩家安装时向 CurseForge 解析下载地址。
- 作者禁止 API 下载的 CurseForge 模组、指纹匹配失败的自建 jar，才上传到本仓库 `mods` Release，文件名是 `mods-<sha512前16位>.jar`，旧清单仍然能下载到对应版本；不会覆盖历史文件。
- 如果服务器 `mods` 文件夹里出现重复项，脚本会自动保留一个：
  - 字节完全相同的副本，保留不带 `[中文名]` 前缀的那个；
  - 同一 modId 的多个版本，保留版本号更高（相同则取修改时间更新）的那个。
  控制台会打印每次删掉了什么；本次构建删掉了 1 个重复文件（车万女仆：万法皆通 1.7.0，保留 1.8.1）。
- `pack.toml` 的 `version` 默认是构建日期，仅作展示。
- 脚本会收录 `--mods-dir` 中**所有** `*.jar`。运行更新前请确认目录里没有临时放入的开发/测试 jar（例如测试时临时塞进去的 RailDesk），否则它们也会被发布给所有玩家。
- **不要**在仓库里运行 `packwiz update --all` 后直接提交：那会把模组升到 Modrinth 最新版，可能和服务器不一致。这个仓库的“最新 = 服务器正在用的版本”，以 `build_pack.py` 的结果为准。
- 每次 push 后 GitHub Actions 会运行 `tools/verify_pack.py` 检查哈希链。
- GitHub Pages 从 `main` 分支根目录发布，根目录的 `index.html` 是玩家首页（`.nojekyll` 关闭 Jekyll 静态处理）；push 后通常 1 分钟内生效。`pack.toml`、`index.toml`、`mods/`、`template/` 等仍按原路径静态提供。
- 玩家首页会读取 `pack.toml` 和 `tools/last-build.json` 展示当前清单版本与模组数量；修改清单后无需手改页面里的数字。

### 来源回退说明

- **Modrinth 优先**：精确 SHA-512 命中时，玩家从 Modrinth CDN 下载。
- **CurseForge 其次**：设置 `CURSEFORGE_API_KEY` 后，构建脚本会用指纹查询未命中的 jar；当前 25 个未命中 Modrinth 的 jar 中有 22 个可以这样匹配且允许 API 下载。玩家端安装器会自行解析 CurseForge 下载地址，**玩家不需要 CurseForge API key**。
- **GitHub Release 兜底**：当前仍有 3 个 jar 走 Release，分别是 `crndisplaynext-0.3.0-alpha.jar`、`dungeons-and-taverns-v4.4.4.jar`、`railways-0.2.0-beta.2+neoforge-mc1.21.1-local.jar`。
- CurseForge 不提供客户端/服务端 `side` 信息，所以 CurseForge 匹配的模组按 `both` 处理；当前这 22 个原本就都是双端模组。之后的客户端专用模组排除仍按 modId/文件名规则处理。
- 需要临时关闭 CurseForge 回退时传 `--no-curseforge`。API key 只从环境变量读取，不会写入仓库或 `last-build.json`。

### 排除客户端专用辅助模组

`tools/build_pack.py` 默认会读取 `tools/exclude-mods.txt`。文件每行写一个不区分大小写的子串，匹配模组的 modId、显示名或 jar 文件名；匹配到的 jar 不会进入玩家清单：`--exclude-file` 可以另指文件，传空字符串可关闭排除。

当前策略是排除非游玩向的客户端专用工具（录像、回放、投影/蓝图投影）：

```
replaymod
flashback
litematica
schematica
```

注意：**2026-12-15 的导出包里没有上述任何模组**。这次实际被排除的 jar 为 0 个；12 个 Modrinth 标记为客户端专用的模组（Better Advancements、Boat Item View、CustomSkinLoader、Cut Through、Durability Tooltip、Immersive UI、InvMove、InvMoveCompats、JER、LambDynamicLights、libIPN、Prism）都属于实用类/UI 类，已保留。JEI、Jade 这类标记为双端的实用模组也照常保留。

`Exposure`（摄影）和 `Observable`（性能侦测）在当前模组包中虽然偏内容创作/调试，但 Modrinth 标记为双端必需（server side required），不是客户端专用模组，因此没有放进排除表；如果确实要从客户端去掉，需要一起评估服务端行为。

如果以后要把某个模组加入排除，把它对应的 modId 或文件名特征追加到 `tools/exclude-mods.txt`，重新运行 `build_pack.py` 即可。被排除的模组会从客户端清单中消失（安装器下次启动会自动删除之前装过的文件），但不会影响服务器自己的 `mods` 目录。

### 目录结构

```
pack.toml                 # 清单入口，记录 index 哈希和 MC/NeoForge 版本
index.toml                # 所有受管文件的路径 + SHA-512 + 元数据标记
mods/*.pw.toml            # 每个模组的下载地址或 CurseForge project/file ID、哈希、side
template/BlueIsland-Server-prism.zip  # Prism 实例模板（含两个 packwiz installer jar）
server/sync-mods.bat      # 服务端启动前同步脚本
index.html                # GitHub Pages 玩家首页（安装 / 使用 / FAQ）
assets/                   # 首页样式、脚本、Logo、分享图等静态资源
.nojekyll                 # 让 GitHub Pages 按纯静态文件发布
tools/build_pack.py       # 从服务器 mods 目录重建清单（Modrinth → CurseForge → Release）
tools/exclude-mods.txt    # 客户端专用工具排除表
tools/make_template.py    # 重新生成 Prism 模板（MC/加载器变化时才需要）
tools/verify_pack.py      # 哈希链校验（CI 也会跑）
tools/verify_site.py      # 玩家首页本地资源与锚点检查（CI 也会跑）
tools/last-build.json     # 最近一次构建的统计、来源映射、排除和去重记录
```

### 服务端同步（可选）

打包器也可以管理服务端自己的模组，避免服务端和玩家各自手动维护：

1. 把 `packwiz-installer-bootstrap.jar` 和 `packwiz-installer.jar` 放到服务端根目录（与 `run.bat` 同级）。这两个 jar 在 Prism 模板里已经带了，也可以从模板 zip 的 `.minecraft/` 下取出。
2. 把 `server/sync-mods.bat` 也放进去，确认里面 `java` 路径可用。
3. 先运行 `sync-mods.bat`，成功后再运行原来的 `run.bat`；也可以把它整合进启动脚本。
4. 安装器只会安装 `both` 和 `server` 侧的模组，客户端专用模组不会装到服务端。

注意：和客户端一样，第一次使用前服务端 `mods/` 里手工放置的旧 jar 不在安装器记录中，不会自动清理。若要完全由清单管理，请先用干净的服务端 `mods/` 目录试运行一次并备份。`-s server` 会让安装器按清单中的 `side` 过滤。

### 模板重建

只有以下情况需要动模板：Minecraft/NeoForge 版本升级、安装器命令变更、希望更新内置的 packwiz-installer 版本，或者仓库/页面地址变化。执行：

```powershell
python tools/make_template.py
```

然后重新上传 `template/BlueIsland-Server-prism.zip` 到 `mods` Release（同名覆盖即可）：

```powershell
gh release upload mods template/BlueIsland-Server-prism.zip --clobber
```

### 关于 Release 里的 jar

当前清单只有 3 个 jar 仍由本仓库 Release 提供（`CRN Display Native Extended`、`Dungeons and Taverns`、`Railways` 本地版）。另外 22 个此前放在 Release 的 jar 已通过 CurseForge 指纹回退迁移到 CurseForge 来源，并且已经从 Release 中清理；现在 Release 只保留当前清单引用的 3 个 jar 和 Prism 模板。

仓库是公开的，Release 中的 jar 对所有人可见可下载；继续使用前请自行确认相关模组的许可证/分发条款允许这样分发。若某个模组不允许再分发，需要从清单中移除并让玩家单独安装——这会破坏完全一键更新，建议优先寻找允许分发的来源或 Modrinth/CurseForge 上的同版本文件。

---

## 相关链接

- [packwiz 官方文档](https://packwiz.infra.link/)
- [packwiz-installer 使用说明](https://packwiz.infra.link/tutorials/installing/packwiz-installer/)
- [packwiz 元数据格式](https://packwiz.infra.link/reference/pack-format/mod-toml/)
- [Prism Launcher](https://prismlauncher.org/)
- 清单入口（GitHub Pages）：<https://hybrizat.github.io/BlueIsland-Server/pack.toml>
- 仓库地址：<https://github.com/Hybrizat/BlueIsland-Server>
