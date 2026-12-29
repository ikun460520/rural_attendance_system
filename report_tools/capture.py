"""通过 Chrome DevTools Protocol 驱动无头 Edge，登录后逐页截图。"""

import base64
import json
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.request

BASE_URL = "http://127.0.0.1:5173"
DEBUG_PORT = 9333
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

WORKSPACE = r"C:\Users\11111\Documents\deepseek-harness\default-workspace"
OUT_DIR = os.path.join(WORKSPACE, "screenshots_rural")
PROFILE_DIR = os.path.join(WORKSPACE, ".edge-rural")

VIEW_W, VIEW_H = 1200, 800


class WebSocket:
    def __init__(self, url: str):
        hostport, _, path = url[5:].partition("/")
        path = "/" + path
        host, _, port = hostport.partition(":")
        self.sock = socket.create_connection((host, int(port or 80)), timeout=30)
        self.sock.settimeout(60)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (
            f"GET {path} HTTP/1.1\r\nHost: {hostport}\r\n"
            "Upgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(request.encode())
        self.buf = b""
        while b"\r\n\r\n" not in self.buf:
            chunk = self.sock.recv(8192)
            if not chunk:
                raise RuntimeError("WebSocket 握手失败")
            self.buf += chunk
        head, _, self.buf = self.buf.partition(b"\r\n\r\n")
        if b"101" not in head.split(b"\r\n")[0]:
            raise RuntimeError("WebSocket 握手被拒绝")

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(262144)
            if not chunk:
                raise RuntimeError("连接已关闭")
            self.buf += chunk
        data, self.buf = self.buf[:n], self.buf[n:]
        return data

    def send(self, text):
        payload = text.encode()
        header = bytearray([0x81])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        mask = os.urandom(4)
        header += mask
        body = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + body)

    def recv(self):
        chunks = []
        while True:
            b0, b1 = self._read(2)
            fin = b0 & 0x80
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read(8))[0]
            if b1 & 0x80:
                self._read(4)
            chunks.append(self._read(length))
            if fin:
                break
        return b"".join(chunks).decode("utf-8", "replace")


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self._id = 0

    def call(self, method, params=None, timeout=60):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            message = json.loads(self.ws.recv())
            if message.get("id") == mid:
                if "error" in message:
                    raise RuntimeError(f"{method} 失败: {message['error']}")
                return message.get("result", {})
        raise TimeoutError(method)


def trim_bottom(path, pad=24):
    """裁掉底部连续的同色空白，改善配图的长宽比。"""
    from PIL import Image

    with Image.open(path) as handle:
        image = handle.convert("RGB")
        width, height = image.size
        pixels = image.load()
        base = pixels[width - 8, height - 8]

        bottom = height
        step = max(width // 60, 1)
        for y in range(height - 1, 0, -1):
            uniform = True
            for x in range(0, width, step):
                color = pixels[x, y]
                if (abs(color[0] - base[0]) > 4
                        or abs(color[1] - base[1]) > 4
                        or abs(color[2] - base[2]) > 4):
                    uniform = False
                    break
            if not uniform:
                bottom = min(height, y + pad)
                break

        if bottom < height - 40:
            image.crop((0, 0, width, bottom)).save(path, "PNG")


def kill_edge():
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)


def launch():
    os.makedirs(PROFILE_DIR, exist_ok=True)
    proc = subprocess.Popen(
        [EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--no-first-run", "--no-default-browser-check", "--disable-extensions",
         "--force-device-scale-factor=1", f"--user-data-dir={PROFILE_DIR}",
         f"--remote-debugging-port={DEBUG_PORT}", f"--window-size={VIEW_W},{VIEW_H}",
         "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(120):
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{DEBUG_PORT}/json/list", timeout=2
            ) as resp:
                targets = json.loads(resp.read().decode())
            pages = [t for t in targets if t.get("type") == "page"
                     and t.get("webSocketDebuggerUrl")]
            if pages:
                return proc, pages[0]["webSocketDebuggerUrl"]
        except Exception:
            pass
        time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("无法连接 Edge 调试端口")


class Browser:
    def __init__(self, cdp):
        self.cdp = cdp
        self.cdp.call("Page.enable")
        self.cdp.call("Runtime.enable")
        self.cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": VIEW_W, "height": VIEW_H, "deviceScaleFactor": 1, "mobile": False,
        })
        self.errors = []

    def goto(self, url, settle=1.6):
        self.cdp.call("Page.navigate", {"url": url})
        for _ in range(150):
            state = self.cdp.call("Runtime.evaluate", {
                "expression": "document.readyState", "returnByValue": True,
            }).get("result", {}).get("value")
            if state == "complete":
                break
            time.sleep(0.1)
        time.sleep(settle)

    def js(self, expression):
        return self.cdp.call("Runtime.evaluate", {
            "expression": expression, "returnByValue": True, "awaitPromise": True,
        }).get("result", {}).get("value")

    def page_height(self):
        # 布局用了 100vh + 内部滚动，先放开高度限制再测量
        self.js(
            "(() => {"
            "if (document.getElementById('__shot_style__')) return 'ok';"
            "const s = document.createElement('style');"
            "s.id = '__shot_style__';"
            "s.textContent = '.app-shell{height:auto !important;min-height:100vh !important;}"
            ".main{overflow:visible !important;}"
            ".el-main{overflow:visible !important;}';"
            "document.head.appendChild(s);"
            "return 'ok';"
            "})()"
        )
        time.sleep(0.7)
        return int(self.js(
            "Math.max(document.body?document.body.scrollHeight:0,"
            f"document.documentElement.scrollHeight,{VIEW_H})"
        ) or VIEW_H)

    def shot(self, path, full=True, max_h=2400):
        height = min(self.page_height(), max_h) if full else VIEW_H
        data = self.cdp.call("Page.captureScreenshot", {
            "format": "png",
            "captureBeyondViewport": bool(full),
            "clip": {"x": 0, "y": 0, "width": VIEW_W, "height": height, "scale": 1},
        })
        with open(path, "wb") as fh:
            fh.write(base64.b64decode(data["data"]))
        if full:
            trim_bottom(path)
        return height

    def shot_to(self, path, selector, index=-1, pad=22):
        """按元素底边裁切，避免在行中间截断。"""
        self.page_height()
        bottom = self.js(
            "(() => {"
            f"const els = [...document.querySelectorAll({selector!r})];"
            "if (!els.length) return 0;"
            f"const idx = {index};"
            "if (idx >= 0) {"
            "  const el = els[Math.min(idx, els.length - 1)];"
            "  if (!el) return 0;"
            "  return Math.ceil(el.getBoundingClientRect().bottom + window.scrollY);"
            "}"
            "let max = 0;"
            "for (const el of els) {"
            "  const b = el.getBoundingClientRect().bottom + window.scrollY;"
            "  if (b > max) max = b;"
            "}"
            "return Math.ceil(max);"
            "})()"
        )
        if not bottom:
            return self.shot(path)

        height = int(min(max(bottom + pad, VIEW_H // 2), 2200))
        data = self.cdp.call("Page.captureScreenshot", {
            "format": "png",
            "captureBeyondViewport": True,
            "clip": {"x": 0, "y": 0, "width": VIEW_W, "height": height, "scale": 1},
        })
        with open(path, "wb") as fh:
            fh.write(base64.b64decode(data["data"]))
        return height

    def reset_session(self):
        """清空 localStorage 与 Cookie，避免上一次运行的登录态残留。"""
        self.goto(f"{BASE_URL}/#/login", settle=1.0)
        self.js("localStorage.clear(); sessionStorage.clear();")
        self.cdp.call("Network.clearBrowserCookies")
        time.sleep(0.5)

    def login(self, username, password):
        self.goto(f"{BASE_URL}/#/login")
        self.js(
            "(() => {"
            "const inputs = document.querySelectorAll('input');"
            f"inputs[0].value='{username}';"
            "inputs[0].dispatchEvent(new Event('input',{bubbles:true}));"
            f"inputs[1].value='{password}';"
            "inputs[1].dispatchEvent(new Event('input',{bubbles:true}));"
            "return inputs.length;"
            "})()"
        )
        time.sleep(0.4)
        clicked = self.js(
            "(() => {"
            "const btn=[...document.querySelectorAll('button')]"
            ".find(b=>b.textContent.replace(/\\s/g,'')==='登录');"
            "if(btn){btn.click();return true;} return false;"
            "})()"
        )
        if not clicked:
            raise RuntimeError(f"登录页未找到登录按钮（账号 {username}）")
        time.sleep(2.4)

        # 校验登录结果，避免带着旧身份继续截图
        who = self.js(
            "(() => {"
            "const el=document.querySelector('.who');"
            "return el?el.textContent.trim():'';"
            "})()"
        )
        token = self.js("localStorage.getItem('token')||''")
        if not token:
            raise RuntimeError(f"登录失败，未取得 token（账号 {username}）")
        print(f"      已登录：{who.split()[0] if who else username}")

    def logout(self):
        self.js(
            "localStorage.removeItem('token');"
            "localStorage.removeItem('user');"
            "location.hash='#/login';"
        )
        time.sleep(1.2)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    kill_edge()
    proc, ws_url = launch()
    ws = WebSocket(ws_url)
    browser = Browser(CDP(ws))

    plan = []
    try:
        # 清掉上一次运行残留的登录态
        browser.reset_session()

        # 登录页单独截
        browser.goto(f"{BASE_URL}/#/login")
        plan.append(("01-login", browser.shot(os.path.join(OUT_DIR, "01-login.png"), full=False)))
        print("[OK] 01-login")

        browser.login("admin", "admin123")
        pages = [
            ("02-dashboard-admin", "#/dashboard", 0),
            ("03-attendance-admin", "#/attendance", 18),
            ("04-subsidy-admin", "#/subsidy", 800),
            ("05-positions", "#/positions", 800),
            ("06-workers", "#/workers", 800),
            ("07-reports", "#/reports", 1500),
            ("08-notices", "#/notices", 800),
            ("09-profile-admin", "#/profile", 800),
        ]
        for name, route, limit in pages:
            browser.goto(f"{BASE_URL}/{route}")
            target = os.path.join(OUT_DIR, f"{name}.png")
            if limit == 0:
                height = browser.shot_to(target, ".panel", -1)
            elif limit < 40:
                height = browser.shot_to(target, ".el-table__row", limit - 1, pad=1)
            else:
                height = browser.shot(target, max_h=limit)
            plan.append((name, height))
            print(f"[OK] {name}  {VIEW_W}x{height}")

        browser.logout()
        browser.login("zhangsan", "123456")
        worker_pages = [
            ("10-dashboard-worker", "#/dashboard", 0),
            ("11-attendance-worker", "#/attendance", 16),
            ("12-leave-worker", "#/leave", 800),
            ("13-subsidy-worker", "#/subsidy", 800),
            ("14-profile-worker", "#/profile", 0),
        ]
        for name, route, limit in worker_pages:
            browser.goto(f"{BASE_URL}/{route}")
            target = os.path.join(OUT_DIR, f"{name}.png")
            if limit == 0:
                height = browser.shot_to(target, ".panel", -1)
            elif limit < 40:
                height = browser.shot_to(target, ".el-table__row", limit - 1, pad=1)
            else:
                height = browser.shot(target, max_h=limit)
            plan.append((name, height))
            print(f"[OK] {name}  {VIEW_W}x{height}")

        errors = browser.js(
            "JSON.stringify(window.__vueErrors__||[])"
        )
        if errors and errors != "[]":
            print("页面错误:", errors)
    finally:
        ws.sock.close()
        proc.terminate()
        time.sleep(1)
        kill_edge()

    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=2)

    print(f"\n共 {len(plan)} 张截图 -> {OUT_DIR}")


if __name__ == "__main__":
    main()
