# Rail Modpack

Minecraft **1.21.1** / **NeoForge 21.1.219** 的服务端模组同步包。

- 玩家只需要一个 Prism Launcher 实例：**每次点启动都会自动检查并更新模组**，不需要 Git，也不需要手动下载/对比版本。
- 维护者只需维护一个 Git 仓库里的 packwiz 清单：**mods 文件夹里的 jar 不进入 Git**。
- 服务端和客户端读取同一份清单，模组版本被精确固定到服务器正在用的 jar。
- 清单之外的客户端自加模组不会被安装器删除。

同步清单地址：

```
https://hybrizat.github.io/rail-modpack/pack.toml
```

当前清单基于 2026-12-15 的服务端 mods 目录冻结而成：205 个唯一模组，其中 181 个按 SHA-512 在 Modrinth 精确匹配，24 个不在 Modrinth 的 jar 放在本仓库的 `mods` Release 中（具体明细见 `tools/last-build.json`）。

---

## 玩家：一键更新

### 0. 准备

1. 安装 [Prism Launcher](https://prismlauncher.org/download/)（Windows 下下载安装包或 portable zip 均可）。
2. 确保电脑有 **Java 21**（Prism 首次启动时会提示选择 Java）。
3. 准备好服务器要求的正版账号登录信息。

### 1. 首次导入（只需一次）

下载实例模板：

- GitHub Release：<https://github.com/Hybrizat/rail-modpack/releases/download/mods/rail-modpack-prism.zip>
- GitHub Pages：<https://hybrizat.github.io/rail-modpack/template/rail-modpack-prism.zip>

在 Prism 中：

1. 点击 **Add Instance**（添加实例）→ 左侧选择 **Import**（导入）。
2. 点击 **Browse**，选择刚下载的 `rail-modpack-prism.zip`；或者直接粘贴上面的下载链接。
3. 确认后 Prism 会创建名为 **Rail Modpack** 的实例，并自动配置 Minecraft 1.21.1 + NeoForge 21.1.219。

### 2. 日常使用

登录账号后，**直接点 Launch（启动）**。

启动前，Prism 自动运行：

```
java -jar packwiz-installer-bootstrap.jar --bootstrap-no-update \
     --bootstrap-main-jar packwiz-installer.jar -s client \
     https://hybrizat.github.io/rail-modpack/pack.toml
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

### 4. 注意事项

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
- [GitHub CLI](https://cli.github.com/)：`gh auth login` 登录有本仓库写权限的账号（脚手架生成时已登录）
- 当前服务器的 `mods` 文件夹

### 更新

```powershell
# 把服务器 mods 作为基准，重建清单；不在 Modrinth 的新 jar 自动上传到 mods Release
python tools/build_pack.py --mods-dir "D:\minecraft-server\mods" --upload-assets

# 校验 pack.toml → index.toml → 元数据 的哈希链
python tools/verify_pack.py

git add -A
git commit -m "update mods from server"
git push
```

说明：

- 脚本会按 jar 的 SHA-512 在 Modrinth 精确查询；如果能匹配到完全相同的文件，就使用 Modrinth CDN 的固定版本元数据。
- 匹配不到的 jar 上传到本仓库 `mods` Release，文件名是 `mods-<sha512前16位>.jar`，旧清单仍然能下载到对应版本；不会覆盖历史文件。
- 如果服务器 `mods` 文件夹里出现重复项，脚本会自动保留一个：
  - 字节完全相同的副本，保留不带 `[中文名]` 前缀的那个；
  - 同一 modId 的多个版本，保留版本号更高（相同则取修改时间更新）的那个。
  控制台会打印每次删掉了什么；本次构建删掉了 3 个重复文件（JEI 副本、Create 中央厨房副本、旧版 Superb Warfare）。
- `pack.toml` 的 `version` 默认是构建日期，仅作展示。
- 脚本会收录 `--mods-dir` 中**所有** `*.jar`。运行更新前请确认目录里没有临时放入的开发/测试 jar（例如测试时临时塞进去的 RailDesk），否则它们也会被发布给所有玩家。
- **不要**在仓库里运行 `packwiz update --all` 后直接提交：那会把模组升到 Modrinth 最新版，可能和服务器不一致。这个仓库的“最新 = 服务器正在用的版本”，以 `build_pack.py` 的结果为准。
- 每次 push 后 GitHub Actions 会运行 `tools/verify_pack.py` 检查哈希链。
- GitHub Pages 从 `main` 分支根目录发布；push 后通常 1 分钟内生效。

### 目录结构

```
pack.toml                 # 清单入口，记录 index 哈希和 MC/NeoForge 版本
index.toml                # 所有受管文件的路径 + SHA-512 + 元数据标记
mods/*.pw.toml            # 每个模组的下载地址、哈希、side、Modrinth 更新信息
template/                 # Prism 实例模板 zip（含两个 packwiz installer jar）
server/sync-mods.bat      # 服务端启动前同步脚本
tools/build_pack.py       # 从服务器 mods 目录重建清单/上传 jar
tools/make_template.py    # 重新生成 Prism 模板（MC/加载器变化时才需要）
tools/verify_pack.py      # 哈希链校验（CI 也会跑）
tools/last-build.json     # 最近一次构建的统计和去重记录
```

### 服务端同步（可选）

打包器也可以管理服务端自己的模组，避免服务端和玩家各自手动维护：

1. 把 `packwiz-installer-bootstrap.jar` 和 `packwiz-installer.jar` 放到服务端根目录（与 `run.bat` 同级）。
2. 把 `server/sync-mods.bat` 也放进去，确认里面 `java` 路径可用。
3. 先运行 `sync-mods.bat`，成功后再运行原来的 `run.bat`；也可以把它整合进启动脚本。
4. 安装器只会安装 `both` 和 `server` 侧的模组，客户端专用模组不会装到服务端。

注意：和客户端一样，第一次使用前服务端 `mods/` 里手工放置的旧 jar 不在安装器记录中，不会自动清理。若要完全由清单管理，请先用干净的服务端 `mods/` 目录试运行一次并备份。`-s server` 会让安装器按清单中的 `side` 过滤。

### 模板重建

只有以下情况需要动模板：Minecraft/NeoForge 版本升级、安装器命令变更、希望更新内置的 packwiz-installer 版本。执行：

```powershell
python tools/make_template.py
```

然后重新上传 `template/rail-modpack-prism.zip` 到 `mods` Release（同名覆盖即可）：

```powershell
gh release upload mods template/rail-modpack-prism.zip --clobber
```

### 关于 Release 里的 jar

24 个不在 Modrinth 的 jar（包括本服的 `Railways` 本地产物、`CRN Display Native Extended`、`通达铁路`、部分 CurseForge 模组）必须由本仓库 Release 提供，才能做到精确版本对齐。仓库是公开的，这些 jar 对所有人可见可下载；继续使用前请自行确认相关模组的许可证/分发条款允许这样分发。若某个模组不允许再分发，需要从清单中移除并让玩家单独安装——这会破坏完全一键更新，建议优先寻找允许分发的来源或 Modrinth 上的同版本文件。

---

## 相关链接

- [packwiz 官方文档](https://packwiz.infra.link/)
- [packwiz-installer 使用说明](https://packwiz.infra.link/tutorials/installing/packwiz-installer/)
- [packwiz 元数据格式](https://packwiz.infra.link/reference/pack-format/mod-toml/)
- [Prism Launcher](https://prismlauncher.org/)
- 清单入口（GitHub Pages）：<https://hybrizat.github.io/rail-modpack/pack.toml>
