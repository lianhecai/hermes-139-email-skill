#!/usr/bin/env python3
"""TLS tunnel for himalaya — wraps implicit TLS (port 993/465) to plain local ports."""
import socket, ssl, threading, sys, os

def tunnel(listen_port, remote_host, remote_port):
    """Listen on listen_port, forward to remote_host:remote_port with TLS."""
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
                    if not data:
                        break
                    dst.sendall(data)
            except:
                pass
            finally:
                src.close()
                dst.close()

        t1 = threading.Thread(target=forward, args=(client, remote), daemon=True)
        t2 = threading.Thread(target=forward, args=(remote, client), daemon=True)
        t1.start()
        t2.start()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} imap|smtp|both")
        sys.exit(1)
    mode = sys.argv[1]
    threads = []
    if mode in ('imap', 'both'):
        t = threading.Thread(target=tunnel, args=(11493, 'imap.139.com', 993), daemon=True)
        t.start()
        threads.append(t)
    if mode in ('smtp', 'both'):
        t = threading.Thread(target=tunnel, args=(10465, 'smtp.139.com', 465), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
