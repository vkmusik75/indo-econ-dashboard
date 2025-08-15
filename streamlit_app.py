# streamlit_app.py (v2)
import streamlit as st
import pandas as pd
import numpy as np
import requests
from datetime import datetime

try:
    import yfinance as yf
except Exception:
    yf = None

try:
    import plotly.express as px
    import plotly.graph_objects as go
except Exception:
    px = None
    go = None

st.set_page_config(page_title="Indonesia Economy & Market Dashboard", page_icon="🇮🇩", layout="wide")

WB_BASE = "https://api.worldbank.org/v2"

ASEAN = {
    "Indonesia": "IDN",
    "Malaysia": "MYS",
    "Vietnam": "VNM",
    "Thailand": "THA",
    "Philippines": "PHL",
    "Singapore": "SGP",
    "Cambodia": "KHM",
    "Laos": "LAO",
    "Myanmar": "MMR",
    "Brunei": "BRN",
    "Timor-Leste": "TLS",
}

INDICATORS = {
    "GDP growth (annual, %)": "NY.GDP.MKTP.KD.ZG",
    "GDP (current US$)": "NY.GDP.MKTP.CD",
    "GDP per capita (current US$)": "NY.GDP.PCAP.CD",
    "Inflation (annual, %)": "FP.CPI.TOTL.ZG",
    "Unemployment (%, modelled ILO)": "SL.UEM.TOTL.ZS",
    "Govt debt (% of GDP)": "GC.DOD.TOTL.GD.ZS",
    "Current account balance (US$)": "BN.CAB.XOKA.CD",
    "FDI, net inflows (US$)": "BX.KLT.DINV.CD.WD",
    "Exports of goods & services (US$)": "NE.EXP.GNFS.CD",
    "Imports of goods & services (US$)": "NE.IMP.GNFS.CD",
    "Broad money growth (annual %)": "FM.LBL.BMNY.ZG",
    "Population (total)": "SP.POP.TOTL",
    "Urban population (% of total)": "SP.URB.TOTL.IN.ZS",
    "Household consumption growth (annual %)": "NE.CON.PRVT.KD.ZG",
}

MARKET_TICKERS = {
    "USD/IDR": "USDIDR=X",
    "Jakarta Composite (JCI)": "^JKSE",
    "Brent Crude": "BZ=F",
    "WTI Crude": "CL=F",
    "Gold": "GC=F",
}

def wb_fetch_indicator(ind_code: str, iso3_list: list, start_year: int, end_year: int) -> pd.DataFrame:
    url = f"{WB_BASE}/country/{';'.join(iso3_list)}/indicator/{ind_code}?format=json&per_page=20000&date={start_year}:{end_year}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, list) or len(data) < 2 or data[1] is None:
        return pd.DataFrame()
    df = pd.DataFrame(data[1])
    if df.empty:
        return df
    df = df[["country", "countryiso3code", "date", "value"]].copy()
    df["date"] = pd.to_numeric(df["date"], errors="coerce")
    df = df.sort_values(["countryiso3code", "date"]).reset_index(drop=True)
    return df

def normalize_index(df: pd.DataFrame, by="countryiso3code") -> pd.DataFrame:
    out = []
    for key, g in df.groupby(by):
        g = g.sort_values("date").copy()
        first = g["value"].dropna().iloc[0] if g["value"].notna().any() else np.nan
        g["value"] = (g["value"] / first) * 100.0 if pd.notna(first) and first != 0 else np.nan
        out.append(g)
    return pd.concat(out, ignore_index=True) if out else df

def compute_yoy(df: pd.DataFrame, by=["countryiso3code"]) -> pd.DataFrame:
    out = []
    for key, g in df.groupby(by):
        g = g.sort_values("date")
        g["value"] = g["value"].pct_change(periods=1) * 100.0
        out.append(g)
    return pd.concat(out, ignore_index=True) if out else df

def plot_series(df: pd.DataFrame, title: str, chart_type="line", yfmt=""):
    if px is None:
        st.line_chart(df.set_index("date")["value"])
        return
    df = df.copy()
    if chart_type == "area":
        fig = px.area(df, x="date", y="value", color="countryiso3code", title=title, labels={"date":"Year","value":""})
    elif chart_type == "scatter":
        fig = px.scatter(df, x="date", y="value", color="countryiso3code", trendline="ols", title=title, labels={"date":"Year","value":""})
    else:
        fig = px.line(df, x="date", y="value", color="countryiso3code", markers=True, title=title, labels={"date":"Year","value":""})
    if yfmt:
        fig.update_yaxes(tickformat=yfmt)
    st.plotly_chart(fig, use_container_width=True, theme="streamlit")

# Sidebar
st.sidebar.header("⚙️ Controls")
min_year, max_year = 1990, datetime.now().year
year_from, year_to = st.sidebar.select_slider("Year range", options=list(range(min_year, max_year+1)), value=(2000, max_year))

ASEAN_KEYS = list(ASEAN.keys())
default_peers = ["Malaysia", "Vietnam", "Thailand"]
pick_peers = st.sidebar.multiselect("Compare with peers", ASEAN_KEYS, default=default_peers)

if "peer_presets" not in st.session_state:
    st.session_state.peer_presets = {}

preset_name = st.sidebar.text_input("Save peer preset (optional name)")
colp1, colp2 = st.sidebar.columns(2)
with colp1:
    if st.button("💾 Save preset") and preset_name.strip():
        st.session_state.peer_presets[preset_name.strip()] = pick_peers
with colp2:
    sel = st.selectbox("📁 Load preset", ["—"] + list(st.session_state.peer_presets.keys()))
    if sel != "—":
        pick_peers = st.session_state.peer_presets[sel]

iso_list = ["IDN"] + [ASEAN[p] for p in pick_peers if p != "Indonesia"]

st.sidebar.markdown("---")
st.sidebar.caption("Source: World Bank Open Data; Markets via Yahoo Finance.")

# Header & KPIs
st.title("🇮🇩 Indonesia Economy & Market Dashboard")
st.caption("Public data with ASEAN comparisons and flexible analysis tools.")

def latest_val(ind_code):
    d = wb_fetch_indicator(ind_code, ["IDN"], year_from, year_to)
    if d.empty or d["value"].dropna().empty:
        return None, None
    row = d.dropna(subset=["value"]).sort_values("date").iloc[-1]
    return row["value"], int(row["date"])

k1, k2, k3, k4, k5 = st.columns(5)
gdp_g, gdp_y = latest_val(INDICATORS["GDP growth (annual, %)"])
inf, inf_y = latest_val(INDICATORS["Inflation (annual, %)"])
unemp, unemp_y = latest_val(INDICATORS["Unemployment (%, modelled ILO)"])
pop, pop_y = latest_val(INDICATORS["Population (total)"])
debt, debt_y = latest_val(INDICATORS["Govt debt (% of GDP)"])

k1.metric("GDP Growth", f"{gdp_g:.1f}%" if gdp_g is not None else "—", help=f"Year: {gdp_y or '—'}")
k2.metric("Inflation", f"{inf:.1f}%" if inf is not None else "—", help=f"Year: {inf_y or '—'}")
k3.metric("Unemployment", f"{unemp:.1f}%" if unemp is not None else "—", help=f"Year: {unemp_y or '—'}")
k4.metric("Population", f"{pop:,.0f}" if pop is not None else "—", help=f"Year: {pop_y or '—'}")
k5.metric("Govt Debt / GDP", f"{debt:.1f}%" if debt is not None else "—", help=f"Year: {debt_y or '—'}")

st.divider()

tab_over, tab_trade, tab_mkt, tab_demo, tab_explore, tab_corr, tab_map = st.tabs(
    ["🧭 Overview", "📦 Trade", "💹 Markets", "👪 Demographics", "🧪 Explorer", "🔗 Correlation", "🗺️ Map (optional)"]
)

with tab_over:
    st.subheader("Macro trends")
    df_gdp = wb_fetch_indicator(INDICATORS["GDP growth (annual, %)"], iso_list, year_from, year_to)
    if not df_gdp.empty:
        plot_series(df_gdp, "GDP growth (annual %)", chart_type="line", yfmt=".1f")
    df_inf = wb_fetch_indicator(INDICATORS["Inflation (annual, %)"], iso_list, year_from, year_to)
    if not df_inf.empty:
        plot_series(df_inf, "Inflation (annual %)", chart_type="line", yfmt=".1f")
    df_un = wb_fetch_indicator(INDICATORS["Unemployment (%, modelled ILO)"], iso_list, year_from, year_to)
    if not df_un.empty:
        plot_series(df_un, "Unemployment rate (%)", chart_type="line", yfmt=".1f")

with tab_trade:
    st.subheader("Trade & External Balances")
    exp_df = wb_fetch_indicator(INDICATORS["Exports of goods & services (US$)"], iso_list, year_from, year_to)
    imp_df = wb_fetch_indicator(INDICATORS["Imports of goods & services (US$)"], iso_list, year_from, year_to)
    if not exp_df.empty and not imp_df.empty:
        st.markdown("**Exports & Imports (current US$)**")
        plot_series(pd.concat([exp_df.assign(series="Exports"), imp_df.assign(series="Imports")]),
                    "Exports & Imports – ASEAN comparison", "line", yfmt="~s")

        id_exp = exp_df[exp_df["countryiso3code"]=="IDN"][["date","value"]].rename(columns={"value":"exports"})
        id_imp = imp_df[imp_df["countryiso3code"]=="IDN"][["date","value"]].rename(columns={"value":"imports"})
        tb = pd.merge(id_exp, id_imp, on="date", how="outer").sort_values("date")
        tb["trade_balance"] = tb["exports"].fillna(0) - tb["imports"].fillna(0)
        tb_plot = tb[["date","trade_balance"]].rename(columns={"trade_balance":"value"})
        tb_plot["countryiso3code"]="IDN"
        plot_series(tb_plot, "Indonesia Trade Balance (US$)", chart_type="area", yfmt="~s")

    cab_df = wb_fetch_indicator(INDICATORS["Current account balance (US$)"], ["IDN"], year_from, year_to)
    if not cab_df.empty:
        plot_series(cab_df, "Current account balance (US$) – Indonesia", "line", yfmt="~s")

with tab_mkt:
    st.subheader("Financial Markets")
    if yf is None:
        st.warning("`yfinance` not installed. Make sure it's in requirements.txt to use this tab.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            ticker_label = st.selectbox("Price series", list(MARKET_TICKERS.keys()), index=0)
            period = st.selectbox("Period", ["1y", "2y", "5y", "10y", "max"], index=1)
            tkr = yf.Ticker(MARKET_TICKERS[ticker_label])
            hist = tkr.history(period=period)
            if not hist.empty:
                st.line_chart(hist["Close"], use_container_width=True)
            else:
                st.info("No data returned for this ticker/period.")
        with c2:
            ticker_label2 = st.selectbox("Compare with", list(MARKET_TICKERS.keys()), index=1)
            period2 = st.selectbox("Period (2nd)", ["1y", "2y", "5y", "10y", "max"], index=0)
            tkr2 = yf.Ticker(MARKET_TICKERS[ticker_label2])
            hist2 = tkr2.history(period=period2)
            if not hist2.empty:
                st.line_chart(hist2["Close"], use_container_width=True)
            else:
                st.info("No data returned for this ticker/period.")

with tab_demo:
    st.subheader("People & Consumers")
    df_pop = wb_fetch_indicator(INDICATORS["Population (total)"], iso_list, year_from, year_to)
    df_urb = wb_fetch_indicator(INDICATORS["Urban population (% of total)"], iso_list, year_from, year_to)
    df_hh = wb_fetch_indicator(INDICATORS["Household consumption growth (annual %)"], iso_list, year_from, year_to)
    if not df_pop.empty:
        plot_series(df_pop, "Population (total)", "area", "~s")
    if not df_urb.empty:
        plot_series(df_urb, "Urban population (% of total)", "line", ".1f")
    if not df_hh.empty:
        plot_series(df_hh, "Household consumption growth (annual %)", "line", ".1f")

with tab_explore:
    st.subheader("Custom Indicator Explorer")
    q = st.text_input("Search indicators", "")
    options = [k for k in INDICATORS.keys() if q.lower() in k.lower()]
    pick = st.multiselect("Select indicators", options, default=options[:1] if options else [])
    chart_type = st.radio("Chart type", ["line", "area", "scatter"], horizontal=True)
    use_yoy = st.checkbox("Show Year-over-Year % change", value=False)
    use_idx = st.checkbox("Normalize to 100 (first year = 100)", value=False)
    yfmt_opt = st.selectbox("Y-axis format", ["default", "percent", "compact money (US$)"], index=0)

    all_frames = []
    for name in pick:
        code = INDICATORS[name]
        df = wb_fetch_indicator(code, iso_list, year_from, year_to)
        if df.empty: 
            continue
        if use_yoy:
            df = compute_yoy(df)
        if use_idx and not use_yoy:
            df = normalize_index(df)
        df["series"] = name
        all_frames.append(df)

    if all_frames:
        out = pd.concat(all_frames, ignore_index=True)
        yfmt = ".1f" if yfmt_opt=="percent" else ("~s" if yfmt_opt.startswith("compact") else "")
        for sname, g in out.groupby("series"):
            st.markdown(f"**{sname}**")
            plot_series(g.dropna(subset=['value']), sname, chart_type=chart_type, yfmt=yfmt)
        st.download_button("⬇️ Download data (CSV)", out.to_csv(index=False).encode("utf-8"),
                           file_name="explorer_data.csv", mime="text/csv")
    else:
        st.info("No data for current selection.")

with tab_corr:
    st.subheader("Correlation Matrix (Indicators x Countries)")
    st.caption("Build a matrix from selected indicators; values use overlapping years only.")
    sel_inds = st.multiselect("Indicators for correlation", list(INDICATORS.keys()), default=[
        "GDP growth (annual, %)",
        "Inflation (annual, %)",
        "Unemployment (%, modelled ILO)",
    ])
    if sel_inds:
        frames = []
        for name in sel_inds:
            code = INDICATORS[name]
            df = wb_fetch_indicator(code, iso_list, year_from, year_to)
            if df.empty: 
                continue
            df = df[["countryiso3code","date","value"]].rename(columns={"value":name})
            frames.append(df)
        if frames:
            base = frames[0]
            for add in frames[1:]:
                base = base.merge(add, on=["countryiso3code","date"], how="inner")
            mats = []
            for c, g in base.groupby("countryiso3code"):
                if g.shape[0] >= 3:
                    mats.append(g.drop(columns=["countryiso3code","date"]).corr())
            if mats:
                M = sum(mats) / len(mats)
                if px is not None:
                    fig = px.imshow(M, text_auto=True, aspect="auto", title="Average correlation across selected countries")
                    st.plotly_chart(fig, use_container_width=True, theme="streamlit")
                st.dataframe(M.style.format("{:.2f}"))
            else:
                st.info("Not enough overlapping data to compute correlations.")
        else:
            st.info("No data returned for the chosen indicators.")

with tab_map:
    st.subheader("Optional: Province Map")
    st.caption("Provide a GeoJSON URL for Indonesia provinces and a CSV with values by province name to render a choropleth.")
    geo_url = st.text_input("GeoJSON URL (e.g., provinces of Indonesia)")
    csv_url = st.text_input("CSV URL (two columns: province,value)")
    if geo_url and csv_url and px is not None:
        try:
            gj = requests.get(geo_url, timeout=20).json()
            dfv = pd.read_csv(csv_url)
            key = st.text_input("GeoJSON feature property for province name", "provinsi")
            fig = px.choropleth(
                dfv,
                geojson=gj,
                locations="province",
                featureidkey=f"properties.{key}",
                color="value",
                projection="mercator",
                title="Province-level values"
            )
            fig.update_geos(fitbounds="locations", visible=False)
            st.plotly_chart(fig, use_container_width=True, theme="streamlit")
        except Exception as e:
            st.error(f"Map render error: {e}")

st.caption("Built with Streamlit • World Bank Open Data • (optional) Yahoo Finance • Plotly")