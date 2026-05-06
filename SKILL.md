---
name: 139-email
description: Complete guide for 139.com (China Mobile) email — setup, read, search, delete via himalaya CLI and Python imaplib. Use when configuring, reading, searching, or deleting emails for leoncai@139.com or any 139.com mailbox.
---

# 139.com Email (China Mobile) — Complete Guide

139.com is China Mobile's free email service. Its IMAP/SMTP servers use **implicit TLS** (TLS from connection start on ports 993/465), which Himalaya CLI does not natively support. This skill covers the TLS tunnel workaround, configuration, and all common email operations.

## Architecture

```
Himalaya ──► localhost:11493 ──[TLS tunnel]──► imap.139.com:993
Himalaya ──► localhost:10465 ──[TLS tunnel]──► smtp.139.com:465
```

## Prerequisites

- **himalaya CLI** (v1.2.0+): `curl -sSL https://raw.githubusercontent.com/pimalaya/himalaya/master/install.sh | PREFIX=~/.local sh`
- **Python 3** (for TLS tunnel and deletion operations)
- **139.com 客户端授权码**: Generate in 139.com webmail → Settings → Client Authorization Code

## 1. Setup

### Step 1: Install Himalaya

```bash
curl -sSL https://raw.githubusercontent.com/pimalaya/himalaya/master/install.sh | PREFIX=$HOME/.local sh
```

### Step 2: Store auth code securely

```bash
mkdir -p ~/.config/himalaya
echo -n "YOUR_AUTH_CODE" > ~/.config/himalaya/139-auth.txt
chmod 600 ~/.config/himalaya/139-auth.txt
```

### Step 3: Deploy TLS tunnel script

Save the script below as `~/.config/himalaya/tls-tunnel.py`:

```python
#!/usr/bin/env python3
"""TLS tunnel — wraps implicit TLS (port 993/465) to plain local ports."""
import socket, ssl, threading, sys

def tunnel(listen_port, remote_host, remote_port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1', listen_port))
    server.listen(5)
    print(f"Tunnel 127.0.0.1:{listen_port} -> {remote_host}:{remote_port} (TLS)", flush=True)
    while True:
        client, addr = server.accept()
        ctx = ssl.create_default_context()
        remote = ctx.wrap_socket(socket.socket(socket.AF_INET), server_hostname=remote_host)
        remote.connect((remote_host, remote_port))
        def forward(src, dst):
            try:
                while True:
                    data = src.recv(4096)
                    if not data: break
                    dst.sendall(data)
            except: pass
            finally:
                src.close()
                dst.close()
        t1 = threading.Thread(target=forward, args=(client, remote), daemon=True)
        t2 = threading.Thread(target=forward, args=(remote, client), daemon=True)
        t1.start(); t2.start()

if __name__ == '__main__':
    import sys
    mode = sys.argv[1] if len(sys.argv) > 1 else 'both'
    threads = []
    if mode in ('imap', 'both'):
        t = threading.Thread(target=tunnel, args=(11493, 'imap.139.com', 993), daemon=True)
        t.start(); threads.append(t)
    if mode in ('smtp', 'both'):
        t = threading.Thread(target=tunnel, args=(10465, 'smtp.139.com', 465), daemon=True)
        t.start(); threads.append(t)
    for t in threads: t.join()
```

### Step 4: Create Himalaya config

Save to `~/.config/himalaya/config.toml`:

```toml
[accounts.139]
email = "YOUR_EMAIL@139.com"
display-name = "Your Name"
default = true

backend.type = "imap"
backend.host = "127.0.0.1"
backend.port = 11493
backend.encryption.type = "none"
backend.login = "YOUR_EMAIL@139.com"
backend.auth.type = "password"
backend.auth.cmd = "cat /home/YOUR_USER/.config/himalaya/139-auth.txt"

message.send.backend.type = "smtp"
message.send.backend.host = "127.0.0.1"
message.send.backend.port = 10465
message.send.backend.encryption.type = "none"
message.send.backend.login = "YOUR_EMAIL@139.com"
message.send.backend.auth.type = "password"
message.send.backend.auth.cmd = "cat /home/YOUR_USER/.config/himalaya/139-auth.txt"
```

### Step 5: Start TLS tunnel (Hermes)

```bash
# In Hermes, use terminal(background=true):
python3 ~/.config/himalaya/tls-tunnel.py both
```

The tunnel must be running for all email operations. If operations fail, check the tunnel first.

### Step 6: Verify

```bash
himalaya folder list
```

## 2. Reading Emails

### List inbox

```bash
himalaya envelope list --page-size 20
# JSON output for scripting:
himalaya envelope list --page-size 50 --output json
```

### Read a specific email

```bash
himalaya message read <ID>
```

### Search/filter with Python

```bash
himalaya envelope list --page-size 50 --output json | python3 -c "
import sys, json
data = json.load(sys.stdin)
# Filter by sender domain
targets = [m for m in data if 'cmbchina' in m['from']['addr']]
# Filter by subject keyword
targets = [m for m in data if '发票' not in m['subject']]
for m in targets:
    print(f\"{m['id']} | {m['date'][:10]} | {m['from']['name']} | {m['subject'][:60]}\")
"
```

## 3. Deleting Emails

**Critical: Do NOT use `himalaya message delete`** — 139.com does not support IMAP MOVE, causing `errno:1404`.

### Reliable method: Python UID EXPUNGE

```python
import imaplib

conn = imaplib.IMAP4('127.0.0.1', 11493)
conn.login('YOUR_EMAIL@139.com', 'YOUR_AUTH_CODE')
conn.select('INBOX')

# Target UIDs (from himalaya output)
targets = ['1349915060', '1349915038', '1349914992']

# UID STORE + UID EXPUNGE (reliable on 139.com)
uid_set = ','.join(targets)
conn.uid('STORE', uid_set, '+FLAGS', '\\Deleted')
conn.uid('EXPUNGE', uid_set)

# Verify
for uid in targets:
    status, data = conn.uid('SEARCH', None, uid)
    print(f"  {uid}: {'STILL THERE' if data[0].decode() else 'GONE'}")

conn.logout()
```

### Incorrect methods (do not use)

- `himalaya message delete <ID>` — fails with `errno:1404`
- `himalaya flag add <ID> deleted` only — marks but does not remove
- Sequence-number-based STORE — numbers shift after expunge, causing wrong deletions

## 4. Sending Emails

```bash
cat << 'EOF' | himalaya template send
From: YOUR_EMAIL@139.com
To: recipient@example.com
Subject: Test Email

Email body here.
EOF
```

## 5. Folder Operations

```bash
himalaya folder list                     # List all folders
himalaya envelope list --folder "Sent"   # List sent mail
himalaya message move <ID> "Archive"     # Move to folder (may not work on 139.com)
```

## Known Pitfalls

| Issue | Cause | Solution |
|-------|-------|----------|
| `HandshakeFailure` on 993 | Himalaya sends STARTTLS on implicit-TLS port | Use TLS tunnel |
| `errno:1404` on delete | 139.com has no MOVE capability | Use Python UID EXPUNGE |
| `cannot prompt boolean` | Wizard needs real TTY | Create config manually |
| Tunnel dies on restart | No auto-start | Restart manually or add to cron @reboot |
| Deleted emails reappear | Expunge not called after flag | Always follow STORE with EXPUNGE |
