<div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
  <button type="button" onclick="setViewMode('auto')">อัตโนมัติ</button>
  <button type="button" onclick="setViewMode('landscape')">แนวนอน</button>
  <button type="button" onclick="setViewMode('portrait')">แนวตั้ง</button>
</div>

<style>
  body[data-view="landscape"] .pc-layout {
    grid-template-columns: minmax(0, 1.35fr) minmax(340px, 1fr);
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
</style>

<script>
  function setViewMode(mode) {
    if (mode === "auto") {
      document.body.removeAttribute("data-view");
      localStorage.removeItem("robo_view_mode");
    } else {
      document.body.setAttribute("data-view", mode);
      localStorage.setItem("robo_view_mode", mode);
    }
  }
  (function () {
    const saved = localStorage.getItem("robo_view_mode");
    if (saved === "landscape" || saved === "portrait") {
      document.body.setAttribute("data-view", saved);
    }
  })();
</script>
