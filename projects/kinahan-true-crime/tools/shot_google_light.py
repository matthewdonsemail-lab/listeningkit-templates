"""Google home page screenshot in LIGHT mode for P02 (matt: not dark mode). Headless Chrome ignores the theme flags
when Windows is dark, so this drives it over the DevTools protocol and emulates prefers-color-scheme: light.
1920x1080 at 2x, hl=en&gl=us (no country lines). Writes clippings/raw/google_home_light.png."""
import base64, json, subprocess, sys, time, urllib.request, os, tempfile
import websocket   # websocket-client
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
prof = os.path.join(tempfile.gettempdir(), "kin_chrome_light")
p = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--remote-debugging-port=9333",
                      f"--user-data-dir={prof}", "--lang=en-US", "about:blank"])
try:
    for _ in range(50):
        try:
            tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json")); break
        except Exception:
            time.sleep(0.2)
    ws = websocket.create_connection(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"])
    n = [0]
    def call(m, **params):
        n[0] += 1; ws.send(json.dumps({"id": n[0], "method": m, "params": params}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == n[0]:
                return r.get("result", {})
    call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=2, mobile=False)
    call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "light"}])
    # Google picks its theme server-side from the Sec-CH-Prefers-Color-Scheme client hint (Windows is dark here)
    call("Network.enable")
    call("Network.setExtraHTTPHeaders", headers={"Sec-CH-Prefers-Color-Scheme": "light"})
    call("Page.enable")
    call("Page.navigate", url="https://www.google.com/?hl=en&gl=us")
    time.sleep(6)
    data = call("Page.captureScreenshot", format="png")["data"]
    open("clippings/raw/google_home_light.png", "wb").write(base64.b64decode(data))
    print("ok")
finally:
    p.kill()
