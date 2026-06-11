---
name: android-create-project
description: >-
  Creates minimal Android projects via android-cli, then android-config-isolation,
  then aligns source namespace to applicationId. Use when scaffolding Android apps.
disable-model-invocation: false
---

# 通过 Android CLI 创建安卓项目

专注**项目脚手架**。配置隔离委托 [android-config-isolation](../android-config-isolation/SKILL.md)；本 skill 负责创建、精简模板、**按配置隔离的 applicationId 对齐源码 namespace**。

SDK、模拟器、设备交互：若已安装 **android-cli** skill 按其说明操作；否则参阅 [Android CLI 文档](https://developer.android.com/tools/agents/android-cli)。

## 路径约定

下文命令默认在 **本 skill 根目录**（含 `SKILL.md` 的目录）执行。`$SKILL` 表示该根路径；配置隔离脚本在同级 `../android-config-isolation/`。

常见安装位置（与 `android-config-isolation` 同级）：

| 宿主 | 个人技能 | 项目技能 |
|------|----------|----------|
| Cursor | `~/.cursor/skills/android-create-project/` | `.cursor/skills/android-create-project/` |
| Claude Code | `~/.claude/skills/android-create-project/` | `.claude/skills/android-create-project/` |
| Git 克隆 | — | `<仓库>/skills/android-create-project/` |

## 职责边界

| 本 skill | android-config-isolation |
|----------|--------------------------|
| `android create` | 配置文件夹生成 + Gradle 集成 |
| 精简模板（MainActivity + theme） | applicationId / 签名 / flavor（Gradle 层） |
| 源码 package / namespace 对齐 | 不改源码 package |

## 编排顺序（create-project.py）

```
1. android create empty-activity     → 模板项目（com.example.*）
2. post-create.py --strip-only       → 删 Navigation 等，保留当前包名
3. config-isolation                  → generate-config + install-config
4. post-create.py --namespace=...    → 源码迁至 applicationId，改 build.gradle namespace
5. android describe                  → 验证
```

**applicationId** 来自配置隔离；**源码 package** 与 **build.gradle namespace** 在步骤 4 与 applicationId 对齐。Gradle 里的 `applicationId` 仍由 properties 驱动（步骤 3 已集成）。

## 团队约定

1. 源码只保留 `MainActivity.kt` + `theme/`
2. MainActivity：`AppTheme` + `Text("Hello Android")`
3. 最终源码 package = 配置隔离的 `applicationId`

## 前置检查

```bash
which android
android info
# 确保同级 android-config-isolation 已安装且 venv 就绪（见其 SKILL.md）
```

## 一键创建

```bash
cd "$SKILL"
python3 scripts/create-project.py --name="<应用名称>" -o <输出目录>
```

## 手动分步

```bash
# 1. 创建 + 精简
android create empty-activity --name="<应用名>" -o <输出目录>
python3 scripts/post-create.py <输出目录> --strip-only

# 2. 配置隔离（见 android-config-isolation skill）
../android-config-isolation/.venv/bin/python \
  ../android-config-isolation/scripts/generate-config.py --output-dir <临时目录>
python3 ../android-config-isolation/scripts/install-config.py <输出目录> \
  --config-folder=... --root-folder=... --flavor=...

# 3. 对齐源码 namespace（applicationId 来自上一步 JSON）
python3 scripts/post-create.py <输出目录> --namespace=<applicationId>
```

## 脚本一览

| 脚本 | 作用 |
|------|------|
| `create-project.py` | 一键编排 |
| `post-create.py --strip-only` | 精简模板，不改包名 |
| `post-create.py --namespace=` | 配置隔离后对齐源码 + namespace |

## 最终结构

```
MyApp/
├── {rootFolder}/                    # 配置隔离
└── app/src/main/java/<w1>/<w2>/<w3>/   # 与 applicationId 一致
    ├── MainActivity.kt
    └── theme/
```
