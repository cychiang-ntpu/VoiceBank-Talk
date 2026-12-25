"""點遍網站每一個連結、按鈕(手機與電腦兩種寬度),每次點完檢查:上方導覽列、☰ 或左邊清單還在,清單和平常一樣,有顯示一頁,沒有左右超出。
   python tools/check_site.py .     (要先 pip install playwright)"""
import functools, http.server, threading, sys, json
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=sys.argv[1])); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f"http://127.0.0.1:{srv.server_port}/"
STATE = """() => { const bar = document.getElementById('bar'), sheet = document.querySelector('#menu .sheet'), on = document.querySelector('section.page.on');
  const menuVisible = (() => { const m = document.getElementById('menu'); if (!m) return false; const r = m.getBoundingClientRect(); return getComputedStyle(m).display !== 'none' && r.width > 50; })();
  const burger = bar && bar.querySelector('button'), bv = burger && burger.offsetParent !== null;
  return { kind: document.contentType, bar: !!bar && bar.getBoundingClientRect().height > 20, menuSide: menuVisible, burger: bv, links: sheet ? sheet.querySelectorAll('a').length : 0,
    site: document.body?.dataset.site || (document.querySelector('#bar .where')?.textContent || ''), page: on?.id || '', title: on?.dataset.title || '', where: document.querySelector('#bar .where')?.textContent || '',
    wide: document.documentElement.scrollWidth > innerWidth + 1 }; }"""
problems, seen = [], set()
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((390, 844), (1280, 900)):
        g = b.new_page(viewport={"width": w, "height": h}); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
        base = {}
        for doc in ("", "manual/", "manual/tablet.html", "manual/tablet-portrait.html"):
            g.goto(U + doc); g.wait_for_timeout(400); base[doc] = g.evaluate(STATE)
        for doc in ("", "manual/", "manual/tablet.html", "manual/tablet-portrait.html"):
            g.goto(U + doc); g.wait_for_timeout(300)
            pages = g.evaluate("[...document.querySelectorAll('section.page')].map(s => s.id)")
            for pid in pages:
                g.goto(U + doc + "#" + pid); g.wait_for_timeout(200)
                # 這一頁看得到的連結與按鈕(頁面內容、頁尾、清單、上方列)
                targets = g.evaluate("""pid => { const sec = document.getElementById(pid); const pick = (root) => root ? [...root.querySelectorAll('a[href], button')] : [];
                  const els = [...pick(sec), ...pick(document.querySelector('footer')), ...pick(document.querySelector('#menu')), ...pick(document.getElementById('bar'))];
                  return els.map((e, i) => { e.dataset.k = 'k' + i; return { k: 'k' + i, href: e.getAttribute('href') || '', text: (e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 30), tag: e.tagName }; }); }""", pid)
                for t in targets:
                    key = (w, doc, pid, t["href"] or t["text"])
                    if key in seen: continue
                    seen.add(key)
                    href = t["href"]
                    if href.startswith(("mailto:", "http://", "https://")) and not href.startswith(U):
                        continue   # 外部連結另外檢查
                    g.goto(U + doc + "#" + pid); g.wait_for_timeout(150); g.evaluate("document.getElementById('menu')?.classList.remove('open')")
                    g.evaluate("pid => { const m = document.getElementById('menu'); if (m) m.classList.add('open'); }", pid) if t["tag"] == "A" and False else None
                    el = g.locator(f'[data-k="{t["k"]}"]')
                    if not el.count():
                        g.evaluate("""pid => { const sec = document.getElementById(pid); const pick = (root) => root ? [...root.querySelectorAll('a[href], button')] : [];
                          [...pick(sec), ...pick(document.querySelector('footer')), ...pick(document.querySelector('#menu')), ...pick(document.getElementById('bar'))].forEach((e, i) => e.dataset.k = 'k' + i); }""", pid)
                    if not el.first.is_visible():
                        burger = g.locator("#bar button")
                        if burger.is_visible() and not g.locator("#menu.open").count(): burger.click(); g.wait_for_timeout(200)
                    if not el.first.is_visible(): continue   # 這個寬度本來就看不到(例如寬螢幕的 ☰)
                    try: el.first.click(timeout=3000)
                    except Exception as e: problems.append(f"{w} {doc or '/'}#{pid} 按不到「{t['text']}」"); continue
                    g.wait_for_timeout(450)
                    s = g.evaluate(STATE); url = g.url.replace(U, "/")
                    if "image" in (s["kind"] or ""): problems.append(f"{w} {doc or '/'}#{pid}「{t['text']}」→ {url} 是一張圖,沒有導覽"); continue
                    if not s["bar"]: problems.append(f"{w} {doc or '/'}#{pid}「{t['text']}」→ {url} 上方導覽列不見"); continue
                    if w >= 1000 and not s["menuSide"]: problems.append(f"{w} {doc or '/'}#{pid}「{t['text']}」→ {url} 左邊清單不見")
                    if w < 1000 and not s["burger"]: problems.append(f"{w} {doc or '/'}#{pid}「{t['text']}」→ {url} ☰ 不見")
                    if not s["page"]: problems.append(f"{w} {doc or '/'}#{pid}「{t['text']}」→ {url} 沒有顯示任何一頁")
                    if s["wide"]: problems.append(f"{w} {url} 左右超出")
                    dest = urlparse(g.url).path.replace(urlparse(U).path, "").lstrip("/")
                    ref = base.get(dest if dest in base else ("manual/" if dest == "manual/index.html" else dest))
                    if ref and s["links"] != ref["links"]: problems.append(f"{w} {url} 清單數量 {s['links']} 和平常 {ref['links']} 不同")
                    if s["page"] and urlparse(g.url).fragment and urlparse(g.url).fragment not in (s["page"],) and not g.evaluate(f"!!document.getElementById({json.dumps(urlparse(g.url).fragment)})"): problems.append(f"{w} {url} 錨點不存在")
                    # 回去
                    if g.locator("#menu.open").count(): g.evaluate("document.getElementById('menu').classList.remove('open')")
        print(w, "clicked", sum(1 for k in seen if k[0] == w), "errors", errs[:3])
        # 外部連結:列出來
    ext = set()
    for doc in ("", "manual/", "manual/tablet.html", "manual/tablet-portrait.html"):
        g.goto(U + doc); ext |= set(g.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => /^(https?:|mailto:)/.test(h))"))
    b.close()
print("外部連結:", sorted(ext))
print("問題:"); [print(" ", x) for x in sorted(set(problems))] if problems else print("  沒有")
