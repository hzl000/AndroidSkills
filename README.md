# AndroidSkills

Agent Skills：Android 项目创建 + 配置隔离方案。适用于 **Cursor**、**Claude Code** 等支持 `SKILL.md` 的 AI 编程助手；核心脚本是普通 Python，不依赖特定 IDE。

| Skill | 说明 | 依赖 |
|-------|------|------|
| [android-config-isolation](skills/android-config-isolation/) | 配置隔离：生成配置文件夹、Gradle/gitignore 集成 | 无 |
| [android-create-project](skills/android-create-project/) | android-cli 创建项目，并调用配置隔离 | 需要 config-isolation（同级安装） |
| [android-restore-white-package](skills/android-restore-white-package/) | 还原白包：最小 diff 去除广告/买量/商业化 SDK | 无 |

> **建议一次安装全部 skill**（`-a`），`android-create-project` 依赖同目录下的 `android-config-isolation`。

## 前置要求

- [Android CLI](https://developer.android.com/tools/agents/android-cli)（`android` 在 PATH）
- Python 3.10+
- 任一支持 Agent Skills 的宿主（Cursor、Claude Code 等）

```bash
# macOS ARM 安装 Android CLI
curl -fsSL https://dl.google.com/android/cli/latest/darwin_arm64/install.sh | bash
```

## 安装（推荐：Git 地址）

### 方式一：`npx skills`（Cursor 常见）

```bash
# 安装全部 skill 到 ~/.cursor/skills/（推荐）
npx skills add hzl000/AndroidSkills -a -g -y

# 或只装其中一个（create-project 需已安装 config-isolation）
npx skills add hzl000/AndroidSkills -s android-config-isolation -g -y
npx skills add hzl000/AndroidSkills -s android-restore-white-package -g -y
```

### 方式二：`skills-pm`

```bash
npm i -g skills-pm   # 或 npx skills-pm

skills-pm add hzl000/AndroidSkills -a -g
```

### 方式三：Git 克隆后复制

**Cursor（个人）：**

```bash
git clone https://github.com/hzl000/AndroidSkills.git
cp -r AndroidSkills/skills/android-config-isolation ~/.cursor/skills/
cp -r AndroidSkills/skills/android-create-project ~/.cursor/skills/
```

**Claude Code（个人）：**

```bash
cp -r AndroidSkills/skills/android-config-isolation ~/.claude/skills/
cp -r AndroidSkills/skills/android-create-project ~/.claude/skills/
```

**项目级（团队共享，按宿主选目录）：**

```bash
mkdir -p .cursor/skills    # Cursor
# 或 mkdir -p .claude/skills   # Claude Code
cp -r AndroidSkills/skills/* .cursor/skills/
```

### 方式四：Remote Rule（仅 Cursor）

1. Cursor Settings → Rules → Project Rules → Add Rule → **Remote Rule (GitHub)**
2. 填入：`https://github.com/hzl000/AndroidSkills`

## 安装后：初始化 Python 依赖

`android-config-isolation` 需要本地 venv（**不会**随 git 分发）：

```bash
cd AndroidSkills
./scripts/setup-venv.sh
```

脚本会自动查找以下位置之一：

- `~/.cursor/skills/android-config-isolation/`
- `~/.claude/skills/android-config-isolation/`
- `<仓库>/skills/android-config-isolation/`

或手动（将 `$SKILL` 换成实际安装路径）：

```bash
cd "$SKILL"   # android-config-isolation 根目录
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 使用

在 Agent 对话中（Cursor：`/android-create-project`；Claude Code：引用 skill 名称）：

- **android-create-project** — 一键创建新项目
- **android-config-isolation** — 对已有项目做配置隔离
- **android-restore-white-package** — 还原白包（去广告/去买量/去商业化 SDK，最小改动）

命令行示例（路径按你的安装位置调整）：

```bash
SKILL=~/.cursor/skills/android-create-project   # 或 ~/.claude/skills/...
python3 "$SKILL/scripts/create-project.py" --name="MyApp" -o ./MyApp
```

## 仓库结构

```
AndroidSkills/
├── README.md
├── scripts/
│   └── setup-venv.sh
└── skills/
    ├── android-config-isolation/
    │   ├── SKILL.md
    │   ├── requirements.txt
    │   ├── assets/debug.keystore
    │   └── scripts/
    ├── android-create-project/
    │   ├── SKILL.md
    │   └── scripts/
    └── android-restore-white-package/
        ├── SKILL.md
        ├── patterns.md
        ├── pitfalls.md
        └── checklist.md
```

`npx skills` / `skills-pm` 会从 `skills/` 子目录发现 skill。以后新增 skill，在 `skills/` 下新建文件夹即可，无需新开仓库。
