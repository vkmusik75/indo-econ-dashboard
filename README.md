# Indonesia Economy & Market Dashboard (Streamlit)

A ready-to-deploy Streamlit app that visualizes macroeconomic, trade, demographic, and market data for **Indonesia** with **ASEAN** comparisons using **public data**.

## Features
- KPI tiles (GDP growth, inflation, unemployment, population, government debt)
- Macro, Trade, Markets, Demographics tabs
- Custom Explorer: search & pick indicators, YoY %, index-to-100, chart type
- Correlation matrix across selected indicators
- Optional province-level map (bring your own GeoJSON + CSV at runtime)
- Download CSV of current Explorer view

## Data Sources
- **World Bank Open Data API** (no key required)
- **Yahoo Finance** (via `yfinance`) for USD/IDR, JCI, commodities (optional)

---

## 🚀 Deploy on Streamlit Community Cloud

1. **Create a new GitHub repo** and upload these files:
   - `streamlit_app.py`
   - `requirements.txt`
   - `.streamlit/config.toml` (optional theme)
   - `.streamlit/secrets.toml` (optional, if you use secrets)

2. Go to **share.streamlit.io** → **New app** → connect your GitHub, pick the repo/branch, and set:
   - **Main file path**: `streamlit_app.py`
   - **Python version**: auto (or 3.11+)

3. Click **Deploy**. On first run, Streamlit Cloud installs your requirements and launches the app.

> If you later add secrets (e.g., API keys), open your app on Streamlit Cloud → **Settings** → **Secrets** and paste the contents of `.streamlit/secrets.toml` (filled with your real values).

---

## 🧑‍💻 Run Locally
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

App opens at http://localhost:8501

---

## Customize
- Add more indicators in `INDICATORS` within `streamlit_app.py`.
- Change peers or defaults in the sidebar code.
- Edit `.streamlit/config.toml` to restyle the theme.
- For a province choropleth, provide a public **GeoJSON** URL and a **CSV** with columns: `province,value`.

---

## License
MIT