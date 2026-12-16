"""Runs inside an agent box: 127.0.0.1:3128 -> the unix socket /proxy/sock, then runs the given command."""
import socket, subprocess, sys, threading

from bridge_pump import pump

def serve(srv):
    while True:
        c, _ = srv.accept()
        u = socket.socket(socket.AF_UNIX); u.connect("/proxy/sock")
        for a, b in ((c, u), (u, c)): threading.Thread(target=pump, args=(a, b), daemon=True).start()

srv = socket.create_server(("127.0.0.1", 3128))
threading.Thread(target=serve, args=(srv,), daemon=True).start()
sys.exit(subprocess.run(sys.argv[1:]).returncode)
