
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# -----------------------------
# PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="Pakistan Stock Exchange Dashboard",
    page_icon="📈",
    layout="wide"
)

# -----------------------------
# CUSTOM CSS
# -----------------------------

st.markdown("""
<style>
.main {
    background-color: #f5f7fa;
}
.metric-card {
    background-color: white;
    padding: 15px;
    border-radius: 10px;
}
h1 {
    color: #08783e;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# HEADER
# -----------------------------

st.title("🇵🇰 Pakistan Stock Exchange")
st.subheader("PSX Stock Market Analytics Dashboard")

st.caption(
    "Market analysis, stock prices, technical indicators "
    "and portfolio monitoring."
)

st.divider()

# -----------------------------
# STOCK LIST
# -----------------------------

DEFAULT_STOCKS = [
    "OGDC.KA",
    "PPL.KA",
    "LUCK.KA",
    "HBL.KA",
    "UBL.KA",
    "MEBL.KA",
    "ENGRO.KA",
    "FFC.KA",
    "PSO.KA",
    "MCB.KA"
]

# -----------------------------
# SIDEBAR
# -----------------------------

st.sidebar.title("⚙️ Dashboard Settings")

stock_symbol = st.sidebar.text_input(
    "Enter PSX Symbol",
    value="OGDC"
).upper().strip()

if not stock_symbol.endswith(".KA"):
    stock_symbol += ".KA"

period = st.sidebar.selectbox(
    "Historical Period",
    ["1mo", "3mo", "6mo", "1y", "2y", "5y"],
    index=3
)

interval = st.sidebar.selectbox(
    "Chart Interval",
    ["1d", "1wk", "1mo"],
    index=0
)

show_indicators = st.sidebar.checkbox(
    "Show Technical Indicators",
    value=True
)

# -----------------------------
# DATA DOWNLOAD
# -----------------------------

@st.cache_data(ttl=300)
def get_stock_data(symbol, period, interval):

    ticker = yf.Ticker(symbol)

    data = ticker.history(
        period=period,
        interval=interval,
        auto_adjust=True
    )

    return data


@st.cache_data(ttl=300)
def get_company_info(symbol):

    try:
        return yf.Ticker(symbol).info
    except Exception:
        return {}


# -----------------------------
# FETCH SELECTED STOCK
# -----------------------------

try:
    data = get_stock_data(
        stock_symbol,
        period,
        interval
    )

    if data.empty:
        st.error(
            "No stock data found. Check the PSX symbol "
            "and data provider availability."
        )
        st.stop()

except Exception as e:
    st.error(f"Unable to retrieve stock data: {e}")
    st.stop()

# -----------------------------
# PRICE CALCULATIONS
# -----------------------------

latest_price = float(data["Close"].iloc[-1])

previous_price = (
    float(data["Close"].iloc[-2])
    if len(data) > 1
    else latest_price
)

price_change = latest_price - previous_price

percentage_change = (
    (price_change / previous_price) * 100
    if previous_price != 0
    else 0
)

latest_volume = int(data["Volume"].iloc[-1])

# -----------------------------
# MARKET METRICS
# -----------------------------

st.subheader(f"📊 {stock_symbol} Market Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Latest Price",
    f"PKR {latest_price:,.2f}",
    f"{price_change:+.2f}"
)

col2.metric(
    "Daily Change",
    f"{percentage_change:+.2f}%"
)

col3.metric(
    "Trading Volume",
    f"{latest_volume:,}"
)

col4.metric(
    "52-Week High",
    f"PKR {data['High'].tail(252).max():,.2f}"
)

st.divider()

# -----------------------------
# COMPANY INFORMATION
# -----------------------------

info = get_company_info(stock_symbol)

with st.expander("Company Information"):

    st.write(
        "**Company:**",
        info.get("longName", stock_symbol)
    )

    st.write(
        "**Sector:**",
        info.get("sector", "Not available")
    )

    st.write(
        "**Industry:**",
        info.get("industry", "Not available")
    )

    st.write(
        "**Website:**",
        info.get("website", "Not available")
    )

# -----------------------------
# TECHNICAL INDICATORS
# -----------------------------

data["SMA20"] = data["Close"].rolling(20).mean()
data["SMA50"] = data["Close"].rolling(50).mean()
data["EMA20"] = data["Close"].ewm(span=20).mean()

delta = data["Close"].diff()

gain = delta.clip(lower=0)
loss = -delta.clip(upper=0)

avg_gain = gain.ewm(
    alpha=1/14,
    min_periods=14
).mean()

avg_loss = loss.ewm(
    alpha=1/14,
    min_periods=14
).mean()

rs = avg_gain / avg_loss.replace(0, float("nan"))

data["RSI"] = 100 - (100 / (1 + rs))

ema12 = data["Close"].ewm(span=12).mean()
ema26 = data["Close"].ewm(span=26).mean()

data["MACD"] = ema12 - ema26

data["Signal"] = data["MACD"].ewm(
    span=9
).mean()

# -----------------------------
# STOCK PRICE CHART
# -----------------------------

st.subheader("📈 Historical Stock Performance")

fig = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    vertical_spacing=0.08,
    row_heights=[0.7, 0.3],
    subplot_titles=("Stock Price", "Trading Volume")
)

fig.add_trace(
    go.Candlestick(
        x=data.index,
        open=data["Open"],
        high=data["High"],
        low=data["Low"],
        close=data["Close"],
        name="Price"
    ),
    row=1,
    col=1
)

if show_indicators:

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["SMA20"],
            name="SMA 20",
            line=dict(color="orange", width=1.5)
        ),
        row=1,
        col=1
    )

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["SMA50"],
            name="SMA 50",
            line=dict(color="blue", width=1.5)
        ),
        row=1,
        col=1
    )

fig.add_trace(
    go.Bar(
        x=data.index,
        y=data["Volume"],
        name="Volume",
        marker_color="#13864c"
    ),
    row=2,
    col=1
)

fig.update_layout(
    height=650,
    template="plotly_white",
    xaxis_rangeslider_visible=False,
    hovermode="x unified",
    legend=dict(orientation="h")
)

st.plotly_chart(fig, use_container_width=True)

# -----------------------------
# RSI AND MACD
# -----------------------------

if show_indicators:

    st.subheader("Technical Analysis")

    col1, col2 = st.columns(2)

    latest_rsi = data["RSI"].iloc[-1]

    with col1:

        st.metric(
            "RSI (14)",
            f"{latest_rsi:.2f}"
            if pd.notna(latest_rsi)
            else "N/A"
        )

        if pd.notna(latest_rsi):

            if latest_rsi > 70:
                st.warning("RSI indicates overbought conditions")

            elif latest_rsi < 30:
                st.success("RSI indicates oversold conditions")

            else:
                st.info("RSI is in the neutral range")

    with col2:

        latest_macd = data["MACD"].iloc[-1]
        latest_signal = data["Signal"].iloc[-1]

        st.metric(
            "MACD",
            f"{latest_macd:.2f}"
        )

        if latest_macd > latest_signal:
            st.success("MACD is above its signal line")
        else:
            st.warning("MACD is below its signal line")

    macd_fig = go.Figure()

    macd_fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["MACD"],
            name="MACD"
        )
    )

    macd_fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["Signal"],
            name="Signal"
        )
    )

    macd_fig.update_layout(
        title="MACD Indicator",
        template="plotly_white",
        height=350
    )

    st.plotly_chart(
        macd_fig,
        use_container_width=True
    )

# -----------------------------
# WATCHLIST
# -----------------------------

st.divider()

st.subheader("⭐ PSX Stock Watchlist")

watchlist_input = st.text_input(
    "Watchlist Symbols (comma separated)",
    value=",".join(DEFAULT_STOCKS)
)

watchlist = [
    s.strip().upper()
    for s in watchlist_input.split(",")
    if s.strip()
]

watchlist_data = []

with st.spinner("Loading watchlist..."):

    for symbol in watchlist:

        if not symbol.endswith(".KA"):
            symbol += ".KA"

        try:
            stock = get_stock_data(
                symbol,
                "5d",
                "1d"
            )

            if stock.empty:
                continue

            price = float(stock["Close"].iloc[-1])

            previous = (
                float(stock["Close"].iloc[-2])
                if len(stock) > 1
                else price
            )

            change = price - previous

            change_percent = (
                change / previous * 100
                if previous else 0
            )

            watchlist_data.append({
                "Symbol": symbol.replace(".KA", ""),
                "Price (PKR)": round(price, 2),
                "Change": round(change, 2),
                "Change (%)": round(change_percent, 2),
                "Volume": int(stock["Volume"].iloc[-1])
            })

        except Exception:
            continue

if watchlist_data:

    watchlist_df = pd.DataFrame(watchlist_data)

    st.dataframe(
        watchlist_df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No watchlist data is currently available.")

# -----------------------------
# HISTORICAL DATA TABLE
# -----------------------------

st.divider()

st.subheader("📋 Historical Stock Data")

display_data = data[
    ["Open", "High", "Low", "Close", "Volume"]
].copy()

display_data = display_data.sort_index(
    ascending=False
)

st.dataframe(
    display_data,
    use_container_width=True
)

# -----------------------------
# DOWNLOAD CSV
# -----------------------------

csv = data.to_csv().encode("utf-8")

st.download_button(
    label="⬇️ Download Historical Data (CSV)",
    data=csv,
    file_name=f"{stock_symbol}_historical_data.csv",
    mime="text/csv"
)

# -----------------------------
# FOOTER
# -----------------------------

st.divider()

st.caption(
    "Pakistan Stock Exchange Analytics Dashboard | "
    "Powered by Python, Streamlit and Yahoo Finance."
)

st.caption(
    "Data may be delayed, incomplete or unavailable. "
    "This application is for educational and informational "
    "purposes only and is not investment advice."
)
