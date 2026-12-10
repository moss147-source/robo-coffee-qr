import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VIEW_TOGGLE_HTML = """<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ROBO COFFEE</title>
</head>
<body>
  <button
    type="button"
    id="floatingViewBtn"
    class="floating-view-btn"
    aria-label="สลับแนวหน้าจอ"
    title="สลับแนวหน้าจอ (อัตโนมัติ / แนวนอน / แนวตั้ง)"
    onclick="cycleViewMode()"
  >
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <rect x="7" y="4" width="10" height="16" rx="2"></rect>
      <path d="M3 12a9 9 0 0 1 4-7.5"></path>
      <path d="M21 12a9 9 0 0 1-4 7.5"></path>
      <polyline points="5.5 3 7.5 4.7 5.5 6.5"></polyline>
      <polyline points="18.5 21 16.5 19.3 18.5 17.5"></polyline>
    </svg>
    <span id="floatingViewBadge" class="floating-view-badge">AUTO</span>
  </button>

  <style>
    .floating-view-btn {
      position: fixed;
      left: 14px;
      bottom: 84px;
      z-index: 9999;
      width: 52px;
      height: 52px;
      border-radius: 50%;
      background: #111111;
      color: #ffffff;
      border: 2px solid rgba(255, 255, 255, 0.22);
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.32);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 1px;
      cursor: pointer;
      padding: 0;
      user-select: none;
      -webkit-tap-highlight-color: transparent;
    }
    .floating-view-btn:hover {
      background: #232323;
      transform: translateY(-1px);
    }
    .floating-view-btn:active {
      transform: scale(0.96);
    }
    .floating-view-badge {
      font-size: 8.5px;
      font-weight: 700;
      letter-spacing: 0.4px;
      line-height: 1;
      color: #f3d5b5;
    }

    body[data-view="landscape"] .pc-layout {
      grid-template-columns: minmax(0, 1.35fr) minmax(240px, 1fr);
    }
    body[data-view="landscape"] .pc-right-col {
      position: sticky;
      top: 12px;
    }
    body[data-view="landscape"] .menu-grid-pc {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }

    body[data-view="portrait"] .pc-layout {
      grid-template-columns: minmax(0, 1fr);
    }
    body[data-view="portrait"] .pc-right-col {
      position: static;
    }
    body[data-view="portrait"] .menu-grid-pc {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    @media (max-width: 960px) {
      body:not([data-view]) .pc-layout {
        grid-template-columns: minmax(0, 1fr);
      }
      body:not([data-view]) .pc-right-col {
        position: static;
      }
      body:not([data-view]) .menu-grid-pc {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      body:not([data-view]) .form-row-2 {
        grid-template-columns: minmax(0, 1fr);
      }
    }
  </style>

  <script>
    (function () {
      const MODES = ["auto", "landscape", "portrait"];
      const LABELS = {
        auto: "AUTO",
        landscape: "LAND",
        portrait: "PORT"
      };
      const TITLES = {
        auto: "โหมดปัจจุบัน: อัตโนมัติ (กดเพื่อสลับเป็นแนวนอน)",
        landscape: "โหมดปัจจุบัน: แนวนอน (กดเพื่อสลับเป็นแนวตั้ง)",
        portrait: "โหมดปัจจุบัน: แนวตั้ง (กดเพื่อสลับเป็นอัตโนมัติ)"
      };

      function applyViewMode(mode) {
        const valid = MODES.includes(mode) ? mode : "auto";
        if (valid === "auto") {
          document.body.removeAttribute("data-view");
          localStorage.removeItem("robo_view_mode");
        } else {
          document.body.setAttribute("data-view", valid);
          localStorage.setItem("robo_view_mode", valid);
        }
        const badge = document.getElementById("floatingViewBadge");
        const btn = document.getElementById("floatingViewBtn");
        if (badge) badge.textContent = LABELS[valid];
        if (btn) btn.title = TITLES[valid];
      }

      window.cycleViewMode = function () {
        const current = document.body.getAttribute("data-view") || "auto";
        const next = MODES[(MODES.indexOf(current) + 1) % MODES.length];
        applyViewMode(next);
      };

      const saved = localStorage.getItem("robo_view_mode");
      applyViewMode(saved && MODES.includes(saved) ? saved : "auto");
    })();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = VIEW_TOGGLE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def main():
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
