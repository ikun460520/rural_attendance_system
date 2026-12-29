"""在浏览器里验证个人中心资料修改是否生效。"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from capture import Browser, CDP, WebSocket, kill_edge, launch, BASE_URL

OUT = os.path.join(
    r"C:\Users\11111\Documents\deepseek-harness\default-workspace", "screenshots_rural"
)


def main():
    kill_edge()
    proc, ws_url = launch()
    ws = WebSocket(ws_url)
    browser = Browser(CDP(ws))
    try:
        browser.reset_session()
        browser.login("zhangsan", "123456")
        browser.goto(f"{BASE_URL}/#/profile")

        before = browser.js(
            "(() => {"
            "const t=[...document.querySelectorAll('.el-input__inner')];"
            "return t.map(e=>e.value).filter(Boolean).slice(0,6).join(' | ');"
            "})()"
        )
        print("页面字段:", before)

        # 修改联系电话
        browser.js(
            "(() => {"
            "const inputs=[...document.querySelectorAll('.el-input__inner')];"
            "const target=inputs.find(e=>e.value && /^1\\d{10}$/.test(e.value));"
            "if(!target) return 'no-phone-input';"
            "target.value='13704710066';"
            "target.dispatchEvent(new Event('input',{bubbles:true}));"
            "return 'ok';"
            "})()"
        )
        time.sleep(0.4)

        clicked = browser.js(
            "(() => {"
            "const b=[...document.querySelectorAll('button')]"
            ".find(e=>e.textContent.replace(/\\s/g,'')==='保存资料');"
            "if(!b) return false; b.click(); return true;"
            "})()"
        )
        print("点击保存:", clicked)
        time.sleep(1.8)

        notice = browser.js(
            "(() => {"
            "const m=document.querySelector('.el-message');"
            "return m?m.textContent.trim():'';"
            "})()"
        )
        print("提示信息:", notice)

        height = browser.shot_to(os.path.join(OUT, "09-profile-admin.png"), ".panel", -1)
        print("截图高度:", height)

        browser.goto(f"{BASE_URL}/#/dashboard")
        browser.goto(f"{BASE_URL}/#/profile")
        reloaded = browser.js(
            "(() => {"
            "const inputs=[...document.querySelectorAll('.el-input__inner')];"
            "const p=inputs.find(e=>/^1\\d{10}$/.test(e.value));"
            "return p?p.value:'未找到';"
            "})()"
        )
        print("刷新后电话:", reloaded)
    finally:
        ws.sock.close()
        proc.terminate()
        time.sleep(1)
        kill_edge()


if __name__ == "__main__":
    main()
