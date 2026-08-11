# 还原白包 — 侦察清单

Phase 1 逐项勾选。存在则记录路径，不存在标 N/A。

## Gradle / 构建

- [ ] Firebase BOM / analytics / messaging / crashlytics / config / perf
- [ ] google-services / firebase-crashlytics plugin
- [ ] Adjust / Install Referrer
- [ ] Facebook SDK
- [ ] AdMob / AppLovin / mediation adapters
- [ ] UMP (user-messaging-platform)
- [ ] WorkManager
- [ ] 本地 AAR（talent、买量 SDK 等）
- [ ] `buildConfigField` — APPLOVIN / ADJUST / IP_API / ADID_API 等
- [ ] `resValue` — admob_app_id 等 SDK 字符串

## Manifest

- [ ] **项目类型**：PDF 类 / 非 PDF / **待用户确认**（无法判断时必须询问）
- [ ] `MANAGE_EXTERNAL_STORAGE` — **仅 PDF 类**计划删除；非 PDF 标 N/A 保留
- [ ] `POST_NOTIFICATIONS`（白包通常 UI 短路，可不删声明）
- [ ] `com.google.android.gms.ads.APPLICATION_ID`
- [ ] FCM / WorkManager / 保活 Service / Receiver
- [ ] Facebook / 第三方 InitProvider

## 权限封装（GrantUtils 或等价）

- [ ] `pushAccess` — 计划 → `true`
- [ ] `fileAccessUI` — **仅 PDF 类**计划 → `true`；非 PDF 保持原逻辑
- [ ] `fileAccess` — 计划 → **保持真实**
- [ ] 是否拆成两个方法？若只有一个，需拆分或标注风险

## 用户 / 归因

- [ ] `targetSource` / `changeSource` / `DEVICE_SOURCE`
- [ ] `InstallReferrerClient` 调用点
- [ ] Adjust adid / robot 检测

## 广告

- [ ] `AdmobHandler` / `resolvePull` / `touchSlot`
- [ ] `XXPull` / `XXSlot` 子类列表
- [ ] `PaidCallback` 及引用
- [ ] `admob_*` layout 与 `<include>`
- [ ] `ViewController` / `JumpController`（通常保留）

## 通知 / 保活

- [ ] `PushHelper` 及调用方
- [ ] `PdfTalent` / `KeepCallback` / talent AAR
- [ ] `checkInit` in Application

## 统计 / 配置

- [ ] `LogEnum` 上报 SDK 调用
- [ ] Firebase Remote Config / `ConfigHelper.pullConfig`
- [ ] `setupAdjust` / `setupMeta` 等

## 启动页

- [ ] Splash / `CheckActivity` 的 `duration`
- [ ] `checkEnd()` 是否等广告 slot

## 验证

- [ ] `./gradlew :app:assembleDebug`
- [ ] 无残留 `BuildConfig` SDK 字段引用
- [ ] 无残留对已删 AAR 类的 import
