"""Article screenshots for P09 (Daniel) and P10 (Christopher Jr): the top of each page (headline, standfirst, lead photo),
1080 px wide at 2x, through headless Chrome over the DevTools protocol (as shot_google_light.py).

Cookie / consent banners are hidden with CSS (nothing is accepted), and fixed headers and pop-ups are removed so the
headline isn't covered. Writes clippings/articles/<name>.png.

    py -3.12 projects/kinahan-true-crime/tools/shot_articles.py            (from the repo root; all)
    py -3.12 projects/kinahan-true-crime/tools/shot_articles.py olive_2010  (one)
"""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request
import websocket   # websocket-client

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "clippings", "articles")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
W, H = 1080, 1500
ARTICLES = {
    # Spain
    "olive_2010": "https://theolivepress.es/spain-news/2010/05/25/godfather-arrested-in-huge-spain-raid/",
    "olive_2026_marbella": "https://www.theolivepress.es/spain-news/2026/08/09/daniel-kinahan-spain-from-marbella-mansions-to-a-dublin-cell/",
    "inspain_spain_links": "https://inspain.news/?p=51892",
    # Dubai
    "irishtimes_arrest": "https://www.irishtimes.com/crime-law/2026/04/17/daniel-kinahan-arrested-in-dubai/",
    "national_arrest": "https://www.thenationalnews.com/news/uae/2026/04/18/daniel-kinahan-dubai-arrest/",
    "bellingcat_visas": "https://www.bellingcat.com/news/2026/08/01/welcome-to-dubai-kinahan-cartels-visas-revealed/",
    "irishtimes_dubai_crumble": "https://www.irishtimes.com/crime-law/2024/05/18/the-kinahans-in-dubai-is-their-empire-beginning-to-crumble/",
    "irishtimes_palm_jumeirah": "https://www.irishtimes.com/crime-law/2024/03/09/in-pursuit-of-the-kinahans-from-dublins-oliver-bond-flats-to-dubais-palm-jumeirah/",
    # (The Spanish Eye and ICIJ block headless Chrome, so they're not used)
}
CLEAN = r"""
(() => {
  const sel = ['[id*=consent]','[class*=consent]','[id*=cookie]','[class*=cookie]','[class*=cmp]','[id*=cmp]',
    '[id*=didomi]','[class*=didomi]','[id*=onetrust]','[class*=onetrust]','[id*=sp_message]','[class*=sp_message]',
    '[class*=paywall]','[id*=paywall]','[class*=newsletter]','[class*=modal]','[aria-modal=true]',
    'iframe[src*=consent]','iframe[src*=privacy]'];
  for (const s of sel) document.querySelectorAll(s).forEach(e => { if (e !== document.body && e !== document.documentElement) e.remove(); });
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if ((cs.position === 'fixed' || cs.position === 'sticky') && e.tagName !== 'HTML') e.remove();
  }
  document.documentElement.style.overflow = 'visible'; document.body.style.overflow = 'visible';
  document.body.classList.remove('modal-open'); window.scrollTo(0, 0);
  return 'ok';
})()
"""


def main(names):
    os.makedirs(OUT, exist_ok=True)
    prof = os.path.join(tempfile.gettempdir(), "kin_chrome_articles")
    p = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--remote-debugging-port=9334",
                          f"--user-data-dir={prof}", "--lang=en-GB", "about:blank"])
    try:
        for _ in range(50):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9334/json")); break
            except Exception:
                time.sleep(0.2)
        ws = websocket.create_connection(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"], timeout=60)
        n = [0]

        def call(m, **params):
            n[0] += 1
            ws.send(json.dumps({"id": n[0], "method": m, "params": params}))
            while True:
                r = json.loads(ws.recv())
                if r.get("id") == n[0]:
                    return r.get("result", {})
        call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=2, mobile=False)
        call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "light"}])
        call("Network.enable")
        call("Network.setUserAgentOverride", userAgent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
        call("Page.enable")
        for name in names:
            call("Page.navigate", url=ARTICLES[name])
            time.sleep(9)
            call("Runtime.evaluate", expression=CLEAN)
            time.sleep(1.5)
            call("Runtime.evaluate", expression=CLEAN)
            time.sleep(0.5)
            data = call("Page.captureScreenshot", format="png")["data"]
            open(os.path.join(OUT, name + ".png"), "wb").write(base64.b64decode(data))
            print(name, "ok")
    finally:
        p.kill()


if __name__ == "__main__":
    main(sys.argv[1:] or list(ARTICLES))
