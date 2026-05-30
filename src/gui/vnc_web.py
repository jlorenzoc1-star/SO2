import subprocess
import webbrowser
import time
import os
import signal
import sys
import http.server
import socketserver
import threading
import socket

_ws_process = None
_http_server = None

_NOVNC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "novnc")


def _find_websockify():
    venv = os.path.join(sys.prefix, "bin", "websockify")
    if os.path.exists(venv):
        return venv
    for p in os.environ.get("PATH", "").split(os.pathsep):
        candidate = os.path.join(p, "websockify")
        if os.path.exists(candidate):
            return candidate
    return "websockify"


def _kill_port(port):
    """Mata procesos usando un puerto específico (compatible Linux)."""
    try:
        result = subprocess.run(
            ["fuser", "-k", f"{port}/tcp"],
            capture_output=True, text=True, timeout=3
        )
    except FileNotFoundError:
        # Fallback si fuser no está disponible
        try:
            result = subprocess.run(
                ["lsof", "-ti", f":{port}"],
                capture_output=True, text=True, timeout=3
            )
            for pid in result.stdout.strip().split("\n"):
                if pid and pid.isdigit():
                    try:
                        os.kill(int(pid), signal.SIGTERM)
                    except OSError:
                        pass
        except Exception:
            pass
    except Exception:
        pass


def _free_port(start=6090):
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start


def launch_web_vnc(vnc_port):
    global _ws_process, _http_server

    _cleanup()

    ws_port = _free_port()
    _kill_port(ws_port)
    http_port = _free_port(ws_port + 1)
    _kill_port(http_port)

    ws_bin = _find_websockify()
    _ws_process = subprocess.Popen(
        [ws_bin, str(ws_port), f"127.0.0.1:{vnc_port}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    time.sleep(1.5)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=_NOVNC_DIR, **kwargs)
        def log_message(self, format, *args):
            pass

    _http_server = socketserver.TCPServer(("127.0.0.1", http_port), Handler)
    _http_server.allow_reuse_address = True
    t = threading.Thread(target=_http_server.serve_forever, daemon=True)
    t.start()

    url = f"http://localhost:{http_port}/vnc.html?host=localhost&port={ws_port}&autoconnect=true"
    webbrowser.open(url)
    return url


def _cleanup():
    global _ws_process, _http_server
    if _ws_process:
        try:
            os.killpg(os.getpgid(_ws_process.pid), signal.SIGTERM)
        except:
            pass
        try:
            os.kill(_ws_process.pid, signal.SIGTERM)
        except:
            pass
        _ws_process = None
    if _http_server:
        try:
            _http_server.shutdown()
        except:
            pass
        _http_server = None
