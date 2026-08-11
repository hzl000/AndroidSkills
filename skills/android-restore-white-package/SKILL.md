---
name: android-restore-white-package
description: >-
  Restores an Android app to a white package (clean build without ads, attribution,
  push monetization, or paid-user logic). Guides minimal-diff SDK removal: stub entry
  points, keep UI skeleton, split UI vs functional permissions. Use when the user
  mentions 还原白包, white package, 白包, remove ads/SDK, de-commercialize, or
  strip buy-side/monetization from an Android project. For MANAGE_EXTERNAL_STORAGE removal,
  only applies to PDF-type projects; ask the user if project type is unclear.
disable-model-invocation: false
---

# Android 还原白包

将买量/灰包还原为**白包**：去掉广告、归因、统计、推送保活、远程配置等商业化 SDK，**保留核心业务与代码骨架**。

## 核心原则（不可违背）

> **能不改原代码尽量不改，能删就不改。**

- 在**入口**做短路/空实现，不重写整条业务链
- UI 流程代码尽量保留；只删确定无用的 SDK 专属代码
- 配置**源文件**（peeped、properties）可保留；删的是**打进包的**动态注入

## 白包目标状态

| 维度 | 白包期望 |
|------|----------|
| 用户类型 | 固定自然用户（不买量策略） |
| 广告 | 不拉取、不展示 |
| 通知 | UI 不拦授权；推送逻辑可空实现 |
| 存储 | UI 不拦；功能层仍走真实权限分支（**仅 PDF 类项目**另见下方 MANAGE_EXTERNAL_STORAGE） |
| 启动页 | 不为等广告而长时间空转 |

## 执行流程

### Phase 0 — 确认范围

与用户确认：本次是还原白包，不是重构业务。列出将要**删除 / 短路 / 保留**三类。

**项目类型（必判）**：`MANAGE_EXTERNAL_STORAGE` 及相关操作（Manifest 权限、`fileAccessUI` 短路、跳转「所有文件访问」设置页等）**仅 PDF 类项目需要处理**。

- **PDF 类信号**（满足多项即可倾向 PDF）：核心业务为 PDF/文档阅读或编辑；存在 `Pdf*` Activity/Fragment、`DocumentFile` 直扫路径、`isExternalStorageManager()` 分支、文档库/文件管理为主流程等
- **无法从代码明确判断时**：**必须主动询问用户**「本项目是否为 PDF 类？是否需要去掉 MANAGE_EXTERNAL_STORAGE 及相关逻辑？」——不得默认按 PDF 处理
- **非 PDF 项目**：保留 `MANAGE_EXTERNAL_STORAGE` 与原有存储权限逻辑，只按通用白包规则处理广告/买量等

### Phase 1 — 侦察（只读）

按 [checklist.md](checklist.md) 扫描项目，输出**差异表**（本项目有什么 SDK、什么没有）。不要凭记忆假设依赖清单。

```bash
# 依赖与注入
rg -l "firebase|adjust|applovin|admob|facebook|work-runtime|installreferrer" --glob "*.gradle*"
rg "buildConfigField|resValue" app/build.gradle.kts

# 权限与用户
rg "MANAGE_EXTERNAL_STORAGE|POST_NOTIFICATIONS" app/src/main/AndroidManifest.xml
rg "fileAccessUI|fileAccess|pushAccess|targetSource|InstallReferrer" app/src

# 广告链
rg "resolvePull|AdmobHandler|XXPull|XXSlot|PaidCallback" app/src

# 启动页
rg "duration|checkEnd|touchSlot" app/src --glob "*Check*"
```

### Phase 2 — 构建层

1. 删除 Gradle 中商业化 SDK 依赖与 plugin（google-services、crashlytics 等）
2. 删除 **打进包** 的 `buildConfigField` / SDK 相关 `resValue`（如 `APPLOVIN_SDK_KEY`、`admob_app_id`）
3. **不删** peeped/properties 等配置源里的字段
4. Manifest 删除广告 meta-data 等 SDK 声明
5. **`MANAGE_EXTERNAL_STORAGE`**：仅当 Phase 0 确认为 **PDF 类项目** 时删除；非 PDF 或类型未确认则**不动**

### Phase 3 — 入口短路（优先于大改）

| 场景 | 典型改法 | 勿做 |
|------|----------|------|
| UI 通知权限 | `pushAccess()` → `true` | 改各 Activity 判断逻辑 |
| UI 文件权限 | `fileAccessUI()` → `true`（**仅 PDF 类**；非 PDF 保持原逻辑） | 与 `fileAccess()` 一并 `true` |
| 功能文件权限 | `fileAccess()` 保持真实判断 | 恒 `true` |
| 自然/买量 | `targetSource()` → `false` | 仅改空 referrer 分支 |
| 广告拉取 | `resolvePull()` → `null` | 删 Handler/Controller |
| SDK 初始化 | `init()` / `checkInit()` 空实现 | 删调用方 |
| 推送 | `PushHelper` 方法空实现 | 删 PushHelper 引用 |

详见 [patterns.md](patterns.md)。

### Phase 4 — 删死代码

可删：SDK 子类（`XXSlot`/`XXPull`）、无人调用的回调类、二进制 AAR、无用广告 layout。

保留：抽象基类（`TypeSlot`、`AdmobPull`）、仍被引用的 Facade（如 `PdfTalent`）、Activity/Dialog 壳。

### Phase 5 — UI 最小改动

- 广告占位 xml → `gone` + `0dp` 空 `FrameLayout`；**不删**各页 `admob_container` / `<include>`
- Facade 方法保留在原对象上，**不内联**到调用方
- 抽象类保持 `abstract`，不为编译改类型

### Phase 6 — 体验与验证

- 启动页：原「等广告」超时缩短（常见 8s → 3s）
- `./gradlew :app:assembleDebug` 必须通过
- 输出变更摘要（删了什么、短路了什么、保留什么）

## 参考

- 模式库：[patterns.md](patterns.md)
- 扫描清单：[checklist.md](checklist.md)
- 常见踩坑：[pitfalls.md](pitfalls.md)

## 完成汇报模板

```markdown
## 还原白包完成

### 项目类型
- PDF 类 / 非 PDF（用户确认或代码判定依据：…）

### 已删除
- 依赖 / 文件 / Manifest 权限 …

### 已短路（入口）
- pushAccess / fileAccessUI / targetSource / resolvePull …

### 已保留（骨架）
- AdmobHandler、ViewController、PdfTalent facade …

### 项目差异（本次特有）
- …
```
