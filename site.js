/*
 * 一次看一頁：和說明書網頁版同一套導覽（上方列、☰ 清單、上一頁／下一頁）。
 * 網址的 # 後面是頁面或頁面裡某一段的 id。
 *
 */
window.siteNav = (() => {
  const bar = document.getElementById('bar'), where = bar.querySelector('.where'), count = bar.querySelector('.count');
  const prog = document.querySelector('#prog i'), menu = document.getElementById('menu'), sheet = menu.querySelector('.sheet');
  const h1 = document.getElementById('title'), fnav = document.getElementById('fnav');
  const pages = [...document.querySelectorAll('#page-zh section.page')], total = pages.length - 1;
  // 分組、網站名字寫在 HTML 上(section 的 data-group、body 的 data-site),首頁和說明書共用這支程式
  const GROUPS = Object.fromEntries(pages.filter(p => p.dataset.group).map(p => [p.id, p.dataset.group])), SITE = document.body.dataset.site || 'VoiceBank 溝通';
  const ZH = { site: SITE, menu: '頁面清單', groups: GROUPS, quick: '圖解說明書（手機、平板）', guide: '',
               prev: '← 上一頁', next: '下一頁 →', count: '第 {i} 頁，共 {n} 頁', dl: '下載 {version} 安裝檔', prerelease: '（候選版）',
               manual_versions: '其他版本的說明書', manual_current: '目前這一版',
               manual_versions_hint: '說明書會跟著軟體更新。機器還沒有更新的話，請看和機器上的版本號相同的那一份；版本號在主畫面上，v 開頭。' };
  let T = ZH;
  const esc = (t) => String(t).replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));


  function build() {
    let html = '<div class="mt">' + esc(T.site) + '</div>';
    pages.forEach((p, i) => {
      if (T.groups[p.id]) html += '<div class="grp">' + esc(T.groups[p.id]) + '</div>';
      html += '<a data-id="' + p.id + '" href="#' + p.id + '"' + (i ? '' : ' class="home"') + '><span class="n">' + (i || '≡') +
              '</span><span>' + esc(p.dataset.title) + '</span></a>';
      for (const s of (p.dataset.sub || '').split(';').filter(Boolean)) { const [href, label] = s.split('|'); html += '<a class="sub" href="' + esc(href) + '">' + esc(label) + '</a>'; }
      const link = (j, cls, label) => '<a class="' + cls + (j < 0 || j > total ? ' off' : '') + '" href="#' +
        (pages[j] ? pages[j].id : 'home') + '"><small>' + esc(label) + '</small>' + (pages[j] ? esc(pages[j].dataset.title) : '') + '</a>';
      const pg = document.createElement('div'); pg.className = 'pager';
      pg.innerHTML = link(i - 1, 'prev', T.prev) + link(i + 1, 'next', T.next);
      p.appendChild(pg);
    });
    sheet.innerHTML = html;
    // 首頁的卡片入口與頁尾的分欄連結，都從同一份頁面清單產生
    const goBox = document.getElementById('go'); if (goBox) goBox.innerHTML = pages.slice(1).map(p =>
      '<a class="tile" href="#' + p.id + '"><b>' + esc(p.dataset.title) + '</b><span>' + esc(p.dataset.blurb || '') + '</span></a>').join('');
    let cols = '', open = false;
    pages.slice(1).forEach(p => {
      if (T.groups[p.id]) { cols += (open ? '</div>' : '') + '<div><b>' + esc(T.groups[p.id]) + '</b>'; open = true; }
      cols += '<a href="#' + p.id + '">' + esc(p.dataset.title) + '</a>';
    });
    fnav.innerHTML = cols + '</div>';
    bar.querySelector('button').setAttribute('aria-label', T.menu);
  }

  function show() {
    const id = decodeURIComponent(location.hash.slice(1)) || 'home';
    const el = document.getElementById(id);
    const sec = (el && el.closest('section.page')) || pages[0], i = pages.indexOf(sec);
    pages.forEach(p => p.classList.toggle('on', p === sec));
    sheet.querySelectorAll('a[data-id]').forEach(a => a.classList.toggle('on', a.dataset.id === sec.id));
    where.textContent = i ? i + '　' + sec.dataset.title : SITE;
    count.textContent = i ? T.count.replace('{i}', i).replace('{n}', total) : '';
    prog.style.width = (100 * i / total) + '%';
    if (h1) h1.hidden = i !== 0;
    const go = () => { if (el && el !== sec) el.scrollIntoView(); else scrollTo(0, 0); };
    go(); setTimeout(go, 60);
  }

  bar.querySelector('button').addEventListener('click', () => menu.classList.toggle('open'));
  menu.addEventListener('click', (e) => { if (e.target === menu || e.target.closest('a')) menu.classList.remove('open'); });
  addEventListener('hashchange', show);
  build(); show();
  return {};
})();
