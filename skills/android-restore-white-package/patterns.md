# 还原白包 — 常见模式

每个模式：**识别信号 → 改哪里 → 不要怎么做**。类名因项目而异，以扫描为准。

---

## 1. UI 权限 vs 功能权限（双入口）

**识别**：两个方法名相近，如 `fileAccessUI` / `fileAccess`、`pushAccess` 仅用于 Activity 判断。

**前提**：`fileAccessUI` 短路、`MANAGE_EXTERNAL_STORAGE` 移除等存储相关白包改动，**仅适用于 PDF 类项目**。无法从代码判断是否为 PDF 时，**必须先询问用户**，不得默认按 PDF 处理。

| 方法 | 用途 | 白包改法（PDF 类） |
|------|------|-------------------|
| `*UI` / 仅 UI 调用 | 是否弹授权页、警告条、启动页跳转 | → `true` |
| 无 UI 后缀 / DocUtils 等调用 | 走 File 直路径还是 MediaStore | **保持真实判断** |

**非 PDF 项目**：`fileAccessUI`、`MANAGE_EXTERNAL_STORAGE`、跳转系统「所有文件访问」设置等**保持原样**。

**不要**：两个都 `return true`（功能层会误走直扫路径，R+ 上可能静默失败）。

**若项目只有一个方法**：新增 `xxxUI()` 返回 `true`，仅改 UI 调用点；功能调用点继续用 `xxx()`。

---

## 2. 自然用户 vs 买量用户

**识别**：`targetSource()`、`DEVICE_SOURCE`、`InstallReferrerClient`、`utm_medium=organic`。

**白包改法**：`targetSource()` 直接 `false`（固定自然用户）。

**不要**：
- 仅改「空 referrer 默认分支」而保留 referrer 解析（易误判）
- 删掉 `changeSource()` 若调试页仍在用

---

## 3. 广告拉取链

**识别**：`XXPull` / `XXSlot`、`AdmobHandler`、`resolvePull`、`touchSlot`、`checkEnd`。

**白包改法**：
- `resolvePull()` → `null`（或 Pull 统一 `onError`）
- `init()` 空实现
- 删 `XXPull`/`XXSlot` 子类；**保留** `AdmobPull`、`TypeSlot` 抽象类
- **不删** `ViewController` / `JumpController`

**不要**：
- 把 `TypeSlot` 改成 `open class` 或删整条 Handler
- 在 `AdmobPull` 里塞 `mInstance` 若用户要求保持抽象类不变

---

## 4. 广告占位布局

**识别**：`admob_ban.xml`、`admob_nav.xml`、`NativeAdView`、`<include layout="@layout/admob_*">`。

**白包改法**：占位 xml 改为空容器：

```xml
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="0dp"
    android:visibility="gone" />
```

**不要**：删各 Activity 里的 `admob_container` 或 `<include>`（改动面大）。

**可删**：仅 SDK 填充用的 layout（如 `admob_nav_big.xml`），且无引用。

---

## 5. Facade 对象（如 PdfTalent）

**识别**：继承自 AAR 的 `KeepCallback`，或集中提供 `getPiCode()`、`getInstallDays()` 等。

**白包改法**：
- 去掉继承，改为独立 `object`
- 保留外部仍在调用的方法签名；实现可简化（如 `getInstallDays() = 3L`）
- 通知相关逻辑删除；**不要**把方法内联到 `SystemViewProvider` 等调用方

---

## 6. 推送 / 保活

**识别**：`PushHelper`、`WorkManager`、FCM service、talent AAR、`KeepCallback`。

**白包改法**：
- `pushAccess()` → `true`
- `PushHelper` 公开方法空实现（保留调用链）
- 删 AAR / WorkManager 依赖；`checkInit()` 可从 `Application` 移除

---

## 7. 统计 / 远程配置

**识别**：Firebase、`LogEnum` 上报、Remote Config、`Adjust.trackEvent`。

**白包改法**：
- `LogEnum.log()` 仅打本地 Log
- 配置只读本地 assets/json
- 删 SDK 依赖；**不要**给 `LogEnum` 加仅服务于已删类的常量

---

## 8. 配置三层

| 层 | 白包处理 |
|----|----------|
| peeped / properties 源文件 | **保留** |
| Gradle `buildConfigField` / SDK `resValue` | **删除** |
| 代码 `BuildConfig.X` / `@string/xxx` | 删引用或删注入后自然消失 |

**不要**：删 peeped 里的 `admobAppId` 键，却忘记删 `resValue("admob_app_id", ...)`。

---

## 9. 启动页超时

**识别**：`CheckActivity` / Splash 中 `duration = 8000`、`checkEnd()` 等广告 slot。

**原因**：原超时用于等广告加载；白包无广告会空转。

**改法**：`duration` 改为 3000（或更短）；`checkEnd`/`touchSlot` 可保留不动。
