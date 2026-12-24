import json
from pathlib import Path

from PyQt6.QtCore import QStandardPaths

CONFIG_DIR = Path(QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.AppConfigLocation
)) / "Safarium"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = CONFIG_DIR / "settings.json"
BOOKMARKS_FILE = CONFIG_DIR / "bookmarks.json"
HISTORY_FILE = CONFIG_DIR / "history.json"
SESSION_FILE = CONFIG_DIR / "session.json"

DEFAULT_SETTINGS = {
    "theme": "dark",
    "homepage": "safarium://newtab",
    "search_engine": "google",
    "font_size": 13,
    "download_dir": str(Path.home() / "Downloads"),
    "block_ads": False,
    "save_passwords": False,
    "background_image": "",
    "user_agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    ),
}


class Settings:
    def __init__(self):
        self._data = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self._data.update(loaded)
            except Exception:
                pass
        if self._data.get("homepage") in (
            "https://www.google.com", "https://www.google.com/", "http://www.google.com"
        ):
            self._data["homepage"] = "safarium://newtab"
            self.save()

    def save(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value


class BookmarkStore:
    def __init__(self):
        self.items = []
        self.load()

    def load(self):
        if BOOKMARKS_FILE.exists():
            try:
                self.items = json.load(open(BOOKMARKS_FILE, encoding="utf-8"))
            except Exception:
                self.items = []

    def save(self):
        try:
            json.dump(self.items, open(BOOKMARKS_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add(self, title, url):
        if any(b["url"] == url for b in self.items):
            return
        self.items.append({"title": title or url, "url": url})
        self.save()

    def remove(self, url):
        self.items = [b for b in self.items if b["url"] != url]
        self.save()


class HistoryStore:
    def __init__(self):
        self.items = []
        self.load()

    def load(self):
        if HISTORY_FILE.exists():
            try:
                self.items = json.load(open(HISTORY_FILE, encoding="utf-8"))
            except Exception:
                self.items = []

    def save(self):
        try:
            json.dump(self.items[-2000:], open(HISTORY_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add(self, title, url):
        if not url or url.startswith("data:text/html") or url == "about:blank":
            return
        self.items.append({"title": title or url, "url": url})
        self.save()

    def clear(self):
        self.items = []
        self.save()