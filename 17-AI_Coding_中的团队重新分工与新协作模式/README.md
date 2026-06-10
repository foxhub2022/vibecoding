# 第 2 课 · 大项目的 AI 重构与工程管线

「AI Coding 带来的范式变革」第 2 课。

把 AI 放进大项目：先读懂结构，再锁住现状，再小步改，再用 Git 和 GitHub workflow 把产出接进确定性验证。每走一步，都留一张能照搬到自己项目里的操作清单。

## 文件导航

| 你想做什么   | 看哪个                                                                          |
| ------------ | ------------------------------------------------------------------------------- |
| 读正文       | [讲义.ipynb](大项目里的 AI：用特征测试做安全重构，用 GitHub 打通协作管线.ipynb) |
| 看代码怎么跑 | [code/README.md](code/README.md)                                                   |
| 带走操作清单 | [materials/](materials/)（7 张行动卡）                                             |

## Python 环境

本课程目录使用独立的 `pyenv` virtualenv：

```bash
ai-coding-17-3.10
```

目录里的 `.python-version` 已绑定这个环境。只要进入本目录，支持 `pyenv` 的终端会自动切到该环境：

```bash
cd "/mnt/e/code/vibeCodeProject/17-AI_Coding_中的团队重新分工与新协作模式"
python --version
```

也可以用启动脚本显式进入环境：

```bash
./start_pyenv.sh
```

如果希望在当前终端会话里激活环境，而不是打开子 shell，用：

```bash
source ./start_pyenv.sh
```

这个环境基于 Python `3.10.20` 创建。若环境在新机器上不存在，可以重新创建：

```bash
pyenv virtualenv 3.10.20 ai-coding-17-3.10
pyenv local ai-coding-17-3.10
```

## 全文结构

讲义正文按 §0–§9 组织，每节对应一个可复用的工作动作。标了链接的，那节配了一张可以照搬到自己项目的行动卡。

| 小节 | 工作动作                               | 带走                                                          |
| ---- | -------------------------------------- | ------------------------------------------------------------- |
| §0  | 大项目里 AI 的三个风险                 | —                                                            |
| §1  | 思维跃迁：人定边界，AI 填实现          | —                                                            |
| §2  | 让 AI 只读遗留代码，产出架构梳理       | [架构梳理行动卡](materials/01_架构梳理行动卡.md)                 |
| §3  | 把现状写成 spec，生成特征测试锁住行为  | [特征测试行动卡](materials/02_特征测试行动卡.md)                 |
| §4  | 小步重构，红绿测试验证行为没变         | [安全重构执行卡](materials/03_安全重构执行卡.md)                 |
| §5  | 另一种难：问题藏在跨文件结构里         | [结构梳理行动卡](materials/04_结构梳理行动卡.md)                 |
| §6  | 用 Git 把 AI 产出接入质量轨道          | —                                                            |
| §7  | 让 spec 活起来：一次性快照 → 状态账本 | [spec ↔ issue 治理行动卡](materials/05_spec_issue治理行动卡.md) |
| §8  | 把 AI 产出放进 GitHub workflow         | [GitHub AI 管线行动卡](materials/06_GitHub_AI管线行动卡.md)      |
| §9  | 收束：生成—验证—修正质量飞轮         | [质量飞轮行动卡](materials/07_质量飞轮行动卡.md)                 |

## Cursor Skill：架构图生成器

本课程安装了 [architecture-diagram-generator](https://github.com/Cocoon-AI/architecture-diagram-generator) Cursor Agent Skill，可在 AI 对话中快速生成暗色调系统架构图。

### 安装位置

```
~/.cursor/skills/architecture-diagram/
├── SKILL.md              # Skill 指令（自动被 Cursor Agent 加载）
└── resources/
    └── template.html     # 生成架构图时使用的 HTML 模板
```

这是**个人级 Skill**（`~/.cursor/skills/`），安装一次后在所有项目中均可使用。

### 使用方法

快捷调用方式

```
/architecture-diagram  
```

在 Cursor 聊天框中，描述你的系统架构，Agent 会自动调用该 Skill 生成 HTML 文件：

```
帮我生成一张架构图：React 前端 + Node.js API + PostgreSQL 数据库，部署在 AWS 上
```

或者明确指定使用 Skill：

```
使用架构图 skill，为以下系统生成架构图：
- CloudFront CDN
- API Gateway + Lambda（Node.js）
- DynamoDB
- S3 静态资源
- Cognito 认证
```

生成的是单个 `.html` 文件，在任意浏览器中打开即可查看，内置导出工具栏（点击 `⋯` 展开）：

| 按钮 | 功能 |
| ---- | ---- |
| 📋 Copy | 复制高清 PNG 到剪贴板 |
| 🖼️ PNG  | 下载高清 PNG 文件 |
| 📄 PDF  | 下载保留暗色主题的 PDF |

### 支持的组件色彩语义

| 组件类型 | 颜色 | 适用场景 |
| -------- | ---- | -------- |
| Frontend | 青色 (Cyan) | 客户端、UI、边缘设备 |
| Backend | 翠绿 (Emerald) | 服务器、API、微服务 |
| Database | 紫色 (Violet) | 数据库、存储、AI/ML |
| Cloud/AWS | 琥珀 (Amber) | 云服务、基础设施 |
| Security | 玫红 (Rose) | 认证、安全组、加密 |
| External | 灰色 (Slate) | 通用、外部系统 |

### 手动重新安装

如果换了新机器，在终端执行：

```bash
mkdir -p ~/.cursor/skills/architecture-diagram/resources

# 下载 SKILL.md
curl -o ~/.cursor/skills/architecture-diagram/SKILL.md \
  https://raw.githubusercontent.com/Cocoon-AI/architecture-diagram-generator/main/architecture-diagram/SKILL.md

# 下载 template.html
curl -o ~/.cursor/skills/architecture-diagram/resources/template.html \
  https://raw.githubusercontent.com/Cocoon-AI/architecture-diagram-generator/main/architecture-diagram/resources/template.html
```

---

## 代码目录

```
code/
  README.md                       每个文件夹的详细说明和运行方法
  01_read_legacy_structure/       §2–§5 的遗留订单系统（上帝文件 + 模块化泥潭）
  04_live_spec_template/          §7 的 spec 治理模板（可直接复制到自己项目）
  05_github_pipeline/             §8 的 GitHub workflow 最小可跑样例
  _backup_instructor/             课程参考资料（不需要阅读）
  演示脚本.md                     课程参考
```

> 文件夹序号和讲义 § 小节一一对应。没有 `02_` `03_` 是因为 §2–§5 共用 `01_` 里的同一套遗留代码。详见 [code/README.md](code/README.md)。
