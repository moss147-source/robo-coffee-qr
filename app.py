  * { box-sizing: border-box; }
  body {
    font-family: "Noto Sans Thai", "Tahoma", sans-serif;
    max-width: 1120px;
    width: 100%;
    margin: 0 auto;
    padding: clamp(10px, 2vw, 20px) clamp(10px, 2.5vw, 24px) 36px clamp(10px, 2.5vw, 24px);
    background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
    color: #2b1810;
    overflow-x: hidden;
  }
  .page-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.45fr) minmax(280px, 0.9fr);
    gap: 16px;
    align-items: start;
  }
  .sticky-side {
    position: sticky;
    top: 14px;
  }
  .card {
    background: #fffaf5;
    border: 2px solid #432818;
    border-radius: 16px;
    padding: clamp(12px, 2vw, 18px);
    margin-bottom: 14px;
    box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14);
    min-width: 0;
  }
  .top-hdr {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px 12px;
    margin-bottom: 12px;
    padding-bottom: 10px;
    border-bottom: 1.5px solid #ddb892;
  }
  h2 { margin: 0; font-size: clamp(16px, 2.2vw, 20px); color: #2b1810; }
  h3 { margin: 14px 0 8px 0; font-size: clamp(13.5px, 1.8vw, 15px); color: #432818; border-left: 4px solid #6f4e37; padding-left: 8px; }
  .menu-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 10px;
  }
  .opt-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px;
  }
  .opt-btn {
    min-width: 0;
    padding: 6px 4px;
    font-size: 11.5px;
    line-height: 1.25;
    text-align: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .nav-links { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .nav-btn { background: #432818; color: #fffaf5; text-decoration: none; padding: 6px 11px; border-radius: 8px; font-size: 12px; font-weight: bold; border: none; cursor: pointer; }
  .nav-btn.sec { background: #f7efe6; color: #432818; border: 1px solid #7f5539; }
  .msg { background: #ede0d4; border: 1.5px solid #432818; color: #2b1810; padding: 8px 12px; border-radius: 10px; font-size: 12.5px; font-weight: bold; margin-bottom: 12px; }
  .msg.err { background: #f8e3dc; border-color: #7c2d12; color: #7c2d12; }
  .staff-order-card { background: #fdf8f2; border: 1.5px solid #ddb892; border-radius: 12px; padding: 10px 12px; margin-bottom: 10px; font-size: 12.5px; color: #2b1810; }
  .staff-order-top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
  .sum-pill { background: #e6ccb2; border: 1px solid #7f5539; padding: 2px 9px; border-radius: 999px; font-weight: bold; color: #2b1810; }
  .staff-order-sub { font-size: 12px; color: #432818; margin-top: 4px; }
  .staff-order-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; align-items: center; }
  .staff-order-actions a { background: #fffaf5; border: 1px solid #7f5539; color: #432818; text-decoration: none; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: bold; }
  .empty-box { background: #f7efe6; border: 1px dashed #b08968; border-radius: 10px; padding: 14px; text-align: center; font-size: 12.5px; color: #2b1810; }
  img, svg { max-width: 100%; height: auto; }

  @media (max-width: 820px) {
    .page-grid {
      grid-template-columns: minmax(0, 1fr);
    }
    .sticky-side {
      position: static;
    }
    .menu-grid {
      grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
    }
  }
