"""Persistent local Unix-socket daemon and tiny C client for fake_gcloud.py.

Dry-run session tests invoke DA_GCLOUD thousands of times across a test run.
Starting a fresh Python interpreter per call costs ~60-80 ms each; keeping one
threaded Python server alive per pytest worker and forwarding argv/environ/cwd
from a small compiled C client drops per-call overhead to ~1 ms while keeping
exact fake_gcloud.py behavior, disk state (state.json / calls.log), signal
termination semantics, and standalone fallback.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import socket
import socketserver
import struct
import subprocess
import tempfile
import threading
import traceback

import fake_gcloud

HERE = Path(__file__).resolve().parent
FAKE_GCLOUD_PY = HERE / "fake_gcloud.py"

_ACTIVE_CLIENT: Path | None = None

CLIENT_C_SOURCE = r"""
#define _POSIX_C_SOURCE 200809L
#include <arpa/inet.h>
#include <errno.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#ifndef PATH_MAX
#define PATH_MAX 4096
#endif

extern char **environ;

static int write_all(int fd, const void *buf, size_t len) {
    const unsigned char *p = (const unsigned char *)buf;
    while (len > 0) {
        ssize_t n = write(fd, p, len);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

static int read_all(int fd, void *buf, size_t len) {
    unsigned char *p = (unsigned char *)buf;
    while (len > 0) {
        ssize_t n = read(fd, p, len);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (n == 0) return -1;
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

static int write_u32(int fd, uint32_t v) {
    uint32_t be = htonl(v);
    return write_all(fd, &be, sizeof(be));
}

static int write_str(int fd, const char *s) {
    uint32_t len = (uint32_t)strlen(s);
    if (write_u32(fd, len) < 0) return -1;
    return len > 0 ? write_all(fd, s, len) : 0;
}

static int copy_stream(int sock, int out_fd, uint32_t remaining) {
    unsigned char buf[65536];
    while (remaining > 0) {
        size_t chunk = remaining < sizeof(buf) ? remaining : sizeof(buf);
        if (read_all(sock, buf, chunk) < 0) return -1;
        if (write_all(out_fd, buf, chunk) < 0) return -1;
        remaining -= (uint32_t)chunk;
    }
    return 0;
}

static void fallback_exec(char **argv) {
    argv[0] = (char *)FALLBACK_PY;
    execv(FALLBACK_PY, argv);
    perror("fake_gcloud_client execv fallback");
    _exit(127);
}

int main(int argc, char **argv) {
    signal(SIGPIPE, SIG_IGN);

    const char *sock_path = getenv("GCLOUD_DAEMON_SOCK");
    if (!sock_path || !sock_path[0]) {
        sock_path = DEFAULT_SOCK;
    }

    int fd = socket(AF_UNIX, SOCK_STREAM, 0);
    if (fd < 0) fallback_exec(argv);

    struct sockaddr_un addr;
    memset(&addr, 0, sizeof(addr));
    addr.sun_family = AF_UNIX;
    if (strlen(sock_path) >= sizeof(addr.sun_path)) {
        close(fd);
        fallback_exec(argv);
    }
    strncpy(addr.sun_path, sock_path, sizeof(addr.sun_path) - 1);

    if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        close(fd);
        fallback_exec(argv);
    }

    char cwd[PATH_MAX];
    if (!getcwd(cwd, sizeof(cwd))) cwd[0] = '\0';
    if (write_str(fd, cwd) < 0) _exit(1);

    uint32_t arg_count = argc > 1 ? (uint32_t)(argc - 1) : 0;
    if (write_u32(fd, arg_count) < 0) _exit(1);
    for (int i = 1; i < argc; i++) {
        if (write_str(fd, argv[i]) < 0) _exit(1);
    }

    uint32_t env_count = 0;
    if (environ) {
        while (environ[env_count]) env_count++;
    }
    if (write_u32(fd, env_count) < 0) _exit(1);
    for (uint32_t i = 0; i < env_count; i++) {
        if (write_str(fd, environ[i]) < 0) _exit(1);
    }

    uint32_t header[3];
    if (read_all(fd, header, sizeof(header)) < 0) _exit(1);
    int32_t rc = (int32_t)ntohl(header[0]);
    uint32_t out_len = ntohl(header[1]);
    uint32_t err_len = ntohl(header[2]);

    if (copy_stream(fd, STDOUT_FILENO, out_len) < 0) _exit(1);
    if (copy_stream(fd, STDERR_FILENO, err_len) < 0) _exit(1);

    close(fd);
    return (int)rc;
}
"""


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("client closed connection")
        buf.extend(chunk)
    return bytes(buf)


def _recv_u32(sock: socket.socket) -> int:
    return struct.unpack("!I", _recv_exact(sock, 4))[0]


def _recv_str(sock: socket.socket) -> str:
    n = _recv_u32(sock)
    if n == 0:
        return ""
    return _recv_exact(sock, n).decode("utf-8", errors="surrogateescape")


class _Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        sock: socket.socket = self.request
        try:
            cwd = _recv_str(sock) or None
            argc = _recv_u32(sock)
            argv = [_recv_str(sock) for _ in range(argc)]
            envc = _recv_u32(sock)
            env: dict[str, str] = {}
            for _ in range(envc):
                entry = _recv_str(sock)
                if "=" in entry:
                    k, v = entry.split("=", 1)
                    env[k] = v
        except (EOFError, OSError):
            return

        try:
            stdout, stderr, rc = fake_gcloud.handle_call(
                argv, env, cwd=cwd, cancel_sock=sock
            )
        except fake_gcloud.ClientDisconnected:
            return
        except Exception:
            stdout = b""
            stderr = traceback.format_exc().encode("utf-8")
            rc = 1

        try:
            header = struct.pack("!iII", rc, len(stdout), len(stderr))
            sock.sendall(header)
            if stdout:
                sock.sendall(stdout)
            if stderr:
                sock.sendall(stderr)
        except OSError:
            pass


class _ThreadingUnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64


def _c_string_literal(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _compile_client(sock_path: Path, out_bin: Path) -> bool:
    compiler = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not compiler:
        return False
    src = out_bin.with_suffix(".c")
    src.write_text(CLIENT_C_SOURCE, encoding="utf-8")
    cmd = [
        compiler,
        "-O2",
        "-std=c99",
        f"-DDEFAULT_SOCK={_c_string_literal(str(sock_path))}",
        f"-DFALLBACK_PY={_c_string_literal(str(FAKE_GCLOUD_PY))}",
        str(src),
        "-o",
        str(out_bin),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return False
    out_bin.chmod(0o755)
    return True


class FakeGcloudDaemon:
    def __init__(self, runtime_dir: Path, sock_path: Path, client_bin: Path, server: _ThreadingUnixServer) -> None:
        self.runtime_dir = runtime_dir
        self.sock_path = sock_path
        self.client_bin = client_bin
        self._server = server
        self._thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)
        shutil.rmtree(self.runtime_dir, ignore_errors=True)

    def __enter__(self) -> FakeGcloudDaemon:
        return self

    def __exit__(self, *_exc) -> None:
        self.stop()


def start_daemon() -> FakeGcloudDaemon | None:
    """Start a Unix-socket fake_gcloud daemon and compile its C client.

    Returns ``None`` if no C compiler is available; callers then fall back to
    ``fake_gcloud.py`` directly.
    """
    # Short path in /tmp so AF_UNIX sun_path stays well under the 104/108-byte limit.
    runtime_dir = Path(tempfile.mkdtemp(prefix="dafg-", dir="/tmp"))
    sock_path = runtime_dir / "s"
    client_bin = runtime_dir / "fake_gcloud_client"
    if not _compile_client(sock_path, client_bin):
        shutil.rmtree(runtime_dir, ignore_errors=True)
        return None
    server = _ThreadingUnixServer(str(sock_path), _Handler)
    return FakeGcloudDaemon(runtime_dir, sock_path, client_bin, server)


def set_active_client(path: Path | None) -> None:
    global _ACTIVE_CLIENT
    _ACTIVE_CLIENT = path


def get_fake_gcloud() -> Path:
    """Return the active fast client binary when the daemon is running, else fake_gcloud.py."""
    if _ACTIVE_CLIENT is not None and _ACTIVE_CLIENT.exists():
        return _ACTIVE_CLIENT
    return FAKE_GCLOUD_PY
