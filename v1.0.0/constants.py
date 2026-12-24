SEARCH_ENGINES = {
    "google": "https://www.google.com/search?q={}",
    "duckduckgo": "https://duckduckgo.com/?q={}",
    "bing": "https://www.bing.com/search?q={}",
    "yandex": "https://yandex.com/search/?text={}",
}

THEME_COLORS = {
    "dark":     {"bg":"#1a1d27","bg2":"#22263a","fg":"#e8eaf0","muted":"#8b8fa8","accent":"#5865f2","border":"#2d3148"},
    "light":    {"bg":"#f5f6fa","bg2":"#ffffff","fg":"#1a1d27","muted":"#5a5f75","accent":"#5865f2","border":"#d0d4e0"},
    "midnight": {"bg":"#0b0d14","bg2":"#141824","fg":"#c7cbe0","muted":"#6b7188","accent":"#7c5cff","border":"#232a3d"},
    "forest":   {"bg":"#12211a","bg2":"#1a2e24","fg":"#d8e8dd","muted":"#7fa08c","accent":"#3fa86a","border":"#274538"},
    "sunset":   {"bg":"#1e1418","bg2":"#2b1c22","fg":"#f0d8d0","muted":"#a08088","accent":"#e06040","border":"#402630"},
    "legacy":   {"bg":"#1a1d27","bg2":"#22263a","fg":"#e8eaf0","muted":"#8b8fa8","accent":"#5865f2","border":"#2d3148"},
}

NEWTAB_TEMPLATE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
  :root {{
    --bg: {bg}; --bg2: {bg2}; --fg: {fg};
    --muted: {muted}; --accent: {accent}; --border: {border};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ height: 100%; background: var(--bg); color: var(--fg);
    font-family: 'Segoe UI', Tahoma, sans-serif; }}
  body {{ display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 28px; padding: 40px 20px;
    background: var(--bg) {bg_image} center/cover no-repeat; }}
  .logo {{
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 8px;
  }}
  .logo img {{
    filter: drop-shadow(0 4px 12px rgba(0,0,0,0.3));
    border-radius: 8px;
  }}
  .search {{ width: min(640px, 90vw); display: flex; gap: 8px; }}
  .search input {{ flex: 1; background: var(--bg2); color: var(--fg);
    border: 1px solid var(--border); border-radius: 22px;
    padding: 12px 20px; font-size: 15px; outline: none; }}
  .search input:focus {{ border-color: var(--accent); }}
  .search button {{ background: var(--accent); color: #fff; border: none;
    border-radius: 22px; padding: 0 24px; font-size: 15px; cursor: pointer; }}
  .shortcuts {{ display: grid; grid-template-columns: repeat(4, 1fr);
    gap: 12px; width: min(640px, 90vw); }}
  .shortcut {{ background: var(--bg2); border: 1px solid var(--border);
    border-radius: 14px; padding: 14px 10px; text-align: center;
    text-decoration: none; color: var(--fg); font-size: 13px;
    transition: transform .12s ease, border-color .12s ease; }}
  .shortcut:hover {{ transform: translateY(-2px); border-color: var(--accent); }}
  .shortcut .icon {{ font-size: 22px; display: block; margin-bottom: 6px; }}
  .footer {{ color: var(--muted); font-size: 12px; margin-top: 8px; }}
</style>
</head>
<body>
  <div class="logo">
    <img src="data:image/png;base64,{logo_b64}" width="72" height="72" alt="Safarium">
  </div>
  <form class="search" onsubmit="return doSearch(event)">
    <input id="q" type="text" placeholder="جستجو در وب..." autocomplete="off" autofocus>
    <button type="submit">جستجو</button>
  </form>
  <div class="shortcuts">
    <a class="shortcut" href="https://www.youtube.com"><span class="icon">▶</span>YouTube</a>
    <a class="shortcut" href="https://github.com"><span class="icon">◉</span>GitHub</a>
    <a class="shortcut" href="https://www.wikipedia.org"><span class="icon">W</span>Wikipedia</a>
    <a class="shortcut" href="https://www.reddit.com"><span class="icon">R</span>Reddit</a>
  </div>
  <div class="footer">Safarium — مرورگر شخصی شما</div>
<script>
  function doSearch(e) {{
    e.preventDefault();
    const q = document.getElementById("q").value.trim();
    if (!q) return false;
    if (/^https?:\\/\\//.test(q) || (q.includes(".") && !q.includes(" "))) {{
      location.href = q.startsWith("http") ? q : "https://" + q;
    }} else {{
      const map = {{
        google: "https://www.google.com/search?q=",
        duckduckgo: "https://duckduckgo.com/?q=",
        bing: "https://www.bing.com/search?q=",
        yandex: "https://yandex.com/search/?text="
      }};
      location.href = (map["{engine}"] || map.google) + encodeURIComponent(q);
    }}
    return false;
  }}
</script>
</body>
</html>
"""