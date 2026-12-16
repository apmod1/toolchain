"""Host side: a CONNECT-only proxy on a unix socket that allows api.anthropic.com:443 and logs every request."""
import os, socket, threading
from bridge_pump import pump
ALLOWED = {"api.anthropic.com:443"}

def handle(c, log):
    head = b""
    while b"\r\n\r\n" not in head and len(head) < 8192:
        d = c.recv(4096)
        if not d: return c.close()
        head += d
    words = head.split(b"\r\n")[0].decode("latin-1").split()
    ok = len(words) == 3 and words[0] == "CONNECT" and words[1] in ALLOWED
    with open(log, "a") as f: f.write("%s %r\n" % ("allow" if ok else "REFUSE", words[:2]))
    if not ok:
        c.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n"); return c.close()
    u = socket.create_connection(("api.anthropic.com", 443), 30); u.settimeout(None)
    c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
    t = threading.Thread(target=pump, args=(u, c), daemon=True); t.start(); pump(c, u)

def start(folder):
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = os.path.join(folder, "sock")
    if os.path.exists(path): os.remove(path)
    srv = socket.socket(socket.AF_UNIX); srv.bind(path); srv.listen(32)
    def loop():
        while True:
            c, _ = srv.accept()
            threading.Thread(target=handle, args=(c, folder + ".log"), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
