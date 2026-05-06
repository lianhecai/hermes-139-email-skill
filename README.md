# hermes-139-email-skill

Hermes Agent skill for managing **139.com (China Mobile / 中国移动) email** via the terminal.

Connect, read, search, and delete emails from 139.com mailboxes using [Himalaya CLI](https://github.com/pimalaya/himalaya) with a Python TLS tunnel workaround.

[English](#english) | [中文](#chinese)

---

## English

### The Problem

139.com's IMAP/SMTP servers use **implicit TLS** (TLS from the first byte on ports 993 and 465). Himalaya CLI only supports STARTTLS (`tls`/`starttls` variants), which sends a plaintext upgrade command — this fails on implicit-TLS servers with a `HandshakeFailure`.

Additionally, 139.com's IMAP server:
- Does **not** support the `MOVE` command (`errno:1404`)
- Has unreliable `EXPUNGE` behavior when called from standard IMAP clients

### The Solution

This skill provides:

1. **TLS tunnel** (`scripts/tls-tunnel.py`) — A lightweight Python proxy that accepts plain TCP connections from Himalaya on `localhost:11493` (IMAP) and `localhost:10465` (SMTP), then wraps them in TLS before forwarding to 139.com's servers.

2. **Himalaya config template** — Pre-configured for the tunnel setup.

3. **Reliable deletion** — Python `imaplib` script using `UID STORE + UID EXPUNGE`, which works consistently on 139.com.

### Quick Start

```bash
# 1. Install Himalaya
curl -sSL https://raw.githubusercontent.com/pimalaya/himalaya/master/install.sh | PREFIX=$HOME/.local sh

# 2. Store your 139.com authorization code
mkdir -p ~/.config/himalaya
echo -n "YOUR_AUTH_CODE" > ~/.config/himalaya/139-auth.txt
chmod 600 ~/.config/himalaya/139-auth.txt

# 3. Copy the TLS tunnel script
cp scripts/tls-tunnel.py ~/.config/himalaya/

# 4. Create himalaya config (see SKILL.md for template)

# 5. Start the tunnel
python3 ~/.config/himalaya/tls-tunnel.py both &

# 6. Test
himalaya folder list
```

### Auth Code

139.com does not accept your login password for IMAP/SMTP. You must generate a **客户端授权码** (Client Authorization Code):

1. Log in to https://mail.10086.cn/
2. Settings (设置) → Email Settings (邮箱设置) → Client Authorization Code (客户端授权码)
3. Generate a new code and use it as the password

### Operations

| Task | Command |
|------|---------|
| List folders | `himalaya folder list` |
| List inbox | `himalaya envelope list --page-size 20` |
| Read email | `himalaya message read <ID>` |
| Search JSON | `himalaya envelope list --page-size 50 --output json` |
| Send email | `cat << EOF \| himalaya template send` (see SKILL.md) |
| Delete email | Python script with UID EXPUNGE (see SKILL.md) |

### Architecture

```
┌──────────┐      plain TCP       ┌─────────────┐      TLS       ┌──────────────────┐
│ Himalaya │ ──────────────────►  │ tls-tunnel  │ ─────────────► │ imap.139.com:993 │
│   CLI    │ ◄──────────────────  │   .py       │ ◄───────────── │ smtp.139.com:465 │
└──────────┘   localhost:11493    └─────────────┘                └──────────────────┘
                                   localhost:10465
```

### Files

- `SKILL.md` — Full Hermes skill with setup, config, operations, and pitfalls
- `scripts/tls-tunnel.py` — TLS tunnel proxy script
- `README.md` — This file

---

## 中文

### 问题

139.com（中国移动邮箱）的 IMAP/SMTP 服务器使用**隐式 TLS**（在 993/465 端口上从连接开始就加密）。Himalaya CLI 只支持 STARTTLS，会在加密端口上发送明文升级指令，导致 `HandshakeFailure` 握手失败。

另外，139.com 的 IMAP 服务器：
- **不支持** `MOVE` 命令（报错 `errno:1404`）
- 标准 IMAP 客户端的 `EXPUNGE` 行为不可靠

### 解决方案

本 skill 提供：

1. **TLS 隧道** (`scripts/tls-tunnel.py`) — 轻量 Python 代理，接收 Himalaya 在 `localhost:11493` (IMAP) 和 `localhost:10465` (SMTP) 的明文连接，包装 TLS 后转发至 139.com 服务器。

2. **Himalaya 配置模板** — 预配置好隧道连接参数。

3. **可靠的删除方法** — Python `imaplib` 脚本使用 `UID STORE + UID EXPUNGE`，在 139.com 上稳定工作。

### 快速开始

```bash
# 1. 安装 Himalaya
curl -sSL https://raw.githubusercontent.com/pimalaya/himalaya/master/install.sh | PREFIX=$HOME/.local sh

# 2. 存储 139.com 客户端授权码
mkdir -p ~/.config/himalaya
echo -n "你的授权码" > ~/.config/himalaya/139-auth.txt
chmod 600 ~/.config/himalaya/139-auth.txt

# 3. 复制 TLS 隧道脚本
cp scripts/tls-tunnel.py ~/.config/himalaya/

# 4. 创建 himalaya 配置（模板见 SKILL.md）

# 5. 启动隧道
python3 ~/.config/himalaya/tls-tunnel.py both &

# 6. 测试
himalaya folder list
```

### 获取授权码

139.com 不接受登录密码用于 IMAP/SMTP，需要生成**客户端授权码**：

1. 登录 https://mail.10086.cn/
2. 设置 → 邮箱设置 → 客户端授权码
3. 生成新授权码，将其作为密码使用

### 操作速查

| 操作 | 命令 |
|------|------|
| 列出文件夹 | `himalaya folder list` |
| 列出收件箱 | `himalaya envelope list --page-size 20` |
| 阅读邮件 | `himalaya message read <ID>` |
| JSON 搜索 | `himalaya envelope list --page-size 50 --output json` |
| 发送邮件 | `cat << EOF \| himalaya template send`（详见 SKILL.md） |
| 删除邮件 | Python UID EXPUNGE 脚本（详见 SKILL.md） |

### 已知陷阱

| 问题 | 原因 | 解决 |
|------|------|------|
| 993 端口握手失败 | Himalaya 在隐式 TLS 端口发 STARTTLS | 使用 TLS 隧道 |
| 删除报 errno:1404 | 139.com 不支持 MOVE 命令 | 使用 Python UID EXPUNGE |
| 标记已删除但未消失 | 没有执行 EXPUNGE | STORE 后必须跟 EXPUNGE |
| 隧道断开后连不上 | 未设置自启动 | 手动重启或加入 cron @reboot |

### License

MIT
