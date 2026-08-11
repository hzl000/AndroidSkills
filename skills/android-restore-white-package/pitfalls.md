# 还原白包 — 常见踩坑

来自真实项目还原经验。Agent 实施前必读。

---

## 权限

| 错误 | 后果 | 正确 |
|------|------|------|
| 未确认项目类型就删 `MANAGE_EXTERNAL_STORAGE` | 非 PDF 应用可能依赖该权限，功能损坏 | 仅 PDF 类删除；无法判断时**先问用户** |
| 非 PDF 项目也改 `fileAccessUI` → `true` | 破坏原有授权引导与合规流程 | 存储 UI 短路**仅 PDF 类** |
| `fileAccess` 与 `fileAccessUI` 都 `true` | R+ 误走 File 直扫，读写失败 | 仅 `fileAccessUI` → `true`（PDF 类） |
| 删 `MANAGE_EXTERNAL_STORAGE` 但 `fileAccess` 仍只查 `isExternalStorageManager()` | 行为正确（恒 false 走 MediaStore），但需确认功能分支存在 | 保持 `fileAccess` 真实判断 |

---

## 用户类型

| 错误 | 后果 | 正确 |
|------|------|------|
| 去掉 Install Referrer 后不改 `targetSource` | `source == null` 时旧逻辑判为买量 | 白包直接 `targetSource() = false` |
| 只改默认分支，仍读 `DEVICE_SOURCE` | 缓存脏数据仍可能判买量 | 白包固定 false，或清空策略需说明 |

---

## 广告

| 错误 | 后果 | 正确 |
|------|------|------|
| 删 Slot 后把 `TypeSlot` 改成 `open class` | 用户要求保持抽象 | 保持 `abstract class` |
| 在 `AdmobPull` 加 `mInstance` | 用户要求 `resolvePull` 直接 null | 只改 Handler |
| 占位 layout 不处理 | 仍显示 AD 骨架 | `gone` + `0dp` |
| 删 `admob_app_id` buildConfig 却留 resValue | 不一致 | 动态注入全删 |

---

## Facade / 内联

| 错误 | 后果 | 正确 |
|------|------|------|
| `getPiCode()` 内联到 Widget/Provider | 违背最小改动，难还原 | 留在 `PdfTalent` |
| 删 `PdfTalent` 但多处仍引用 | 编译失败或大范围改调用方 | 保留轻量 object |

---

## 死代码

| 错误 | 后果 | 正确 |
|------|------|------|
| 删 `PaidCallback` 却在 `LogEnum` 加 `KEY_VALUE` | 无用常量残留 | 删类时不加新常量 |
| 删 talent AAR 不补 `KeepCallback` 本地壳 | 编译失败 | 删 AAR 前确认无继承，或保留最小 API |

---

## 启动页

| 错误 | 后果 | 正确 |
|------|------|------|
| 保留 8s 超时 | 白包空等 | 改为 3s |
| 删 `checkEnd` 整段 | 改动过大 | 仅改 `duration` |

---

## 构建

| 错误 | 后果 | 正确 |
|------|------|------|
| 删依赖不删 google-services plugin | 构建仍找 google-services.json | plugin 与依赖同步删 |
| 删 peeped 配置项 | 用户要求配置源保留 | 只删 Gradle 注入 |
