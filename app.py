* { box-sizing: border-box; }
  body {
    font-family: "Noto Sans Thai", "Tahoma", sans-serif;
    max-width: 1240px;
    width: 100%;
    margin: 0 auto;
    padding: 12px 16px 24px 16px;
    background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
    color: #2b1810;
    overflow-x: hidden;
  }
  .pc-layout {
    display: grid;
    grid-template-columns: minmax(0, 1.35fr) minmax(340px, 1fr);
    gap: 14px;
    align-items: start;
  }
  .pc-right-col {
    display: flex;
    flex-direction: column;
    gap: 12px;
    position: sticky;
    top: 12px;
  }
  .card {
    background: #fffaf5;
    border: 2px solid #432818;
    border-radius: 14px;
    padding: 12px 14px;
    margin-bottom: 0;
    box-shadow: 0 4px 14px rgba(67, 40, 24, 0.12);
    min-width: 0;
  }
  .pc-left-col > .card + .card {
    margin-top: 12px;
  }
  .menu-grid-pc {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }
  .opt-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 4px;
  }
  .opt-btn {
    min-width: 0;
    padding: 4px 3px;
    font-size: 11px;
    line-height: 1.2;
    text-align: center;
    white-space: nowrap;
  }
  img, svg { max-width: 100%; height: auto; }

  @media (max-width: 960px) {
    .pc-layout {
      grid-template-columns: minmax(0, 1fr);
    }
    .pc-right-col {
      position: static;
    }
    .menu-grid-pc {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
