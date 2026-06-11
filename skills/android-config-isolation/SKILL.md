---
name: android-config-isolation
description: >-
  Android 配置隔离方案：生成配置文件夹、集成 gitignore 与 Gradle（签名、flavor、
  applicationId）。默认随机生成 applicationId/rootFolder/flavor；也支持手动指定。
  Use for 配置隔离, 配置文件夹, debug.keystore, flavor setup, or when
  android-create-project needs applicationId before scaffolding.
disable-model-invocation: false
---

# Android 配置隔离方案

将正式环境配置（包名、签名、第三方 ID、资源文件等）与开发环境隔离，避免误用导致账号关联。等价于《配置隔离方案》+ [`index.html`](../../../index.html) 在线工具。

被 [android-create-project](../android-create-project/SKILL.md) 调用；也可单独对已有项目使用。

**随机生成**只是默认实现（`generate-config.py` 未指定参数时），可手动覆盖 `applicationId` / `rootFolder` / `flavor`。

## 路径约定

下文命令默认在 **本 skill 根目录**（含 `SKILL.md` 的目录）执行。`$SKILL` 表示该根路径。

常见安装位置（任选其一，与 `android-create-project` 同级）：

| 宿主 | 个人技能 | 项目技能 |
|------|----------|----------|
| Cursor | `~/.cursor/skills/android-config-isolation/` | `.cursor/skills/android-config-isolation/` |
| Claude Code | `~/.claude/skills/android-config-isolation/` | `.claude/skills/android-config-isolation/` |
| Git 克隆 | — | `<仓库>/skills/android-config-isolation/` |

## 职责边界

| 本 skill | android-create-project |
|----------|------------------------|
| 配置文件夹生成与集成 | `android create` 脚手架 |
| applicationId、签名、flavor | 精简 MainActivity + theme |
| gitignore + Gradle 引用 | 不涉及 |

## 配置文件夹结构

```
{rootFolder}/
├── debug.keystore
├── {rootFolder}.gradle.kts    # 解析 properties、复制 flavor 到 app/src
├── {rootFolder}.properties    # 所有隔离参数（key=value）
└── {flavor}/                  # 文件类配置（assets、res、google-services.json 等）
    ├── assets/
    └── res/xml/
```

## 前置安装

```bash
cd "$SKILL"
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

克隆仓库后也可运行仓库根目录的 `scripts/setup-venv.sh`（会自动查找上述安装位置）。

## 脚本一览

| 脚本 | 作用 |
|------|------|
| `generate-config.py` | 生成配置文件夹，stdout 输出 JSON |
| `integrate-config.py` | 配置文件夹已在项目根时，写入 gitignore + Gradle |
| `install-config.py` | 移入配置文件夹 + integrate |

## 1. 生成配置文件夹

```bash
cd "$SKILL"
.venv/bin/python scripts/generate-config.py [--output-dir <父目录>]
```

默认随机生成 `applicationId`（三词）、`rootFolder`、`flavor`。stdout JSON：`folder`、`rootFolder`、`flavor`、`applicationId`。

手动指定（跳过随机）：

```bash
.venv/bin/python scripts/generate-config.py \
  --namespace=amber.forest.stream \
  --root-folder=meadow \
  --flavor=garden \
  --output-dir <父目录>
```

## 2. 集成到 Android 项目

配置文件夹已在项目根：

```bash
python3 scripts/integrate-config.py <项目目录> \
  --root-folder=<rootFolder> --flavor=<flavor>
```

从外部移入并集成（create-project 使用）：

```bash
python3 scripts/install-config.py <项目目录> \
  --config-folder=<配置文件夹路径> \
  --root-folder=<rootFolder> --flavor=<flavor>
```

### integrate 写入内容

与《配置隔离方案》「配置忽略规则和 build.gradle」一致：

- 根 `.gitignore` 追加 `/{rootFolder}`
- `app/.gitignore`：`/build`、`src/{flavor}`、`{flavor}`
- `settings.gradle.kts`：`apply(from = "{rootFolder}/{rootFolder}.gradle.kts")` + `val {rootFolder}`
- `app/build.gradle.kts`：签名、`applicationId` 从 properties 读取、release 混淆、productFlavors

Gradle sync 后出现 `------------- begin copy flavor` 及 `app/src/{flavor}/`。

## 被 create-project 调用时的顺序

1. *(create-project: `android create` + `post-create --strip-only`)*
2. `generate-config.py` + `install-config.py` → Gradle 层配置隔离
3. *(create-project: `post-create --namespace=<applicationId>` 对齐源码)*

## applicationId 与源码 package / namespace

本 skill **只改 Gradle 层**（`applicationId` 从 properties 读取、签名、flavor），**不修改源码 package**。

| 项 | 本 skill | android-create-project |
|----|----------|------------------------|
| `applicationId`（Gradle） | ✅ properties | — |
| `namespace`（build.gradle） | ❌ | ✅ 与 applicationId 对齐 |
| 源码 `package` | ❌ | ✅ 与 applicationId 对齐 |

对**任意已有项目**单独调用本 skill 时，源码 package 不会自动变更；需自行迁移或走 `create-project` 完整流程。

## 添加隔离参数

**字符串**：写入 `{rootFolder}.properties`，在 `app/build.gradle.kts` 用 `manifestPlaceholders` / `resValue` / `buildConfigField` 引用。

**文件**：放入 `{rootFolder}/{flavor}/` 对应目录，Gradle sync 时自动复制到 `app/src/{flavor}/`。

## 工作流清单

```
任务进度：
- [ ] venv 依赖已安装
- [ ] generate-config 完成，记录 JSON
- [ ] 配置文件夹在项目根目录
- [ ] integrate-config 或 install-config 已执行
- [ ] Gradle sync 出现 copy flavor 日志
```
