import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_FONT_FOLDER = os.path.join(BASE_DIR, "fonts")
os.makedirs(LOCAL_FONT_FOLDER, exist_ok=True)

DEFAULT_THAI_FONT_PATH = os.path.join(LOCAL_FONT_FOLDER, "NotoSansThai-Regular.ttf")
THAI_FONT_URLS = [
    "https://github.com/google/fonts/raw/main/ofl/notosansthai/NotoSansThai%5Bwdth%2Cwght%5D.ttf",
    "https://github.com/google/fonts/raw/main/ofl/notosansthai/static/NotoSansThai-Regular.ttf",
]


def ensure_thai_font_file() -> str:
    if os.path.isfile(DEFAULT_THAI_FONT_PATH) and os.path.getsize(DEFAULT_THAI_FONT_PATH) > 10000:
        return DEFAULT_THAI_FONT_PATH

    for fname in sorted(os.listdir(LOCAL_FONT_FOLDER)):
        if fname.lower().endswith((".ttf", ".otf")):
            fpath = os.path.join(LOCAL_FONT_FOLDER, fname)
            if os.path.isfile(fpath) and os.path.getsize(fpath) > 10000:
                return fpath

    for url in THAI_FONT_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
            if data and len(data) > 10000:
                with open(DEFAULT_THAI_FONT_PATH, "wb") as f:
                    f.write(data)
                return DEFAULT_THAI_FONT_PATH
        except Exception:
            continue

    return ""
