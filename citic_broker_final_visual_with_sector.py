import streamlit as st
import akshare as ak
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

st.set_page_config(page_title="中信建投 · 解套决策系统（终极版）", layout="wide")
st.title("🧠 中信建投（601066）解套决策系统 · 含券商板块趋势")

# ================= 参数 =================
COST = 28.9
POSITION = 0.7
ALLOW_NEGATIVE = st.checkbox("允许非正收益减仓（防守模式）", value=False)

# ================= 数据 =================
@st.cache_data(ttl=3600)
def load_stock():
    df = ak.stock_zh_a_hist("601066", period="daily", start_date="20220101", adjust="qfq")
    df["日期"] = pd.to_datetime(df["日期"])
    return df

@st.cache_data(ttl=3600)
def load_sector():
    df = ak.index_zh_a_hist("399975", period="daily", start_date="20220101")  # 证券公司指数
    df["日期"] = pd.to_datetime(df["日期"])
    return df

df = load_stock()
sector = load_sector()

# ================= 均线 =================
for ma in [5, 10, 20, 60]:
    df[f"MA{ma}"] = df["收盘"].rolling(ma).mean()
    sector[f"MA{ma}"] = sector["收盘"].rolling(ma).mean()

latest = df.iloc[-1]
latest_sector = sector.iloc[-1]

# ================= 个股信号 =================
signal_price_pressure = latest["收盘"] >= df["收盘"].tail(20).max() * 0.99
signal_divergence = latest["收盘"] > latest["MA10"] * 1.06
signal_volume = latest["成交量"] > df["成交量"].rolling(20).mean().iloc[-1]

stock_signal_count = sum([signal_price_pressure, signal_divergence, signal_volume])

# ================= 板块趋势判断 =================
sector_strong = (
    latest_sector["收盘"] > latest_sector["MA20"]
    and latest_sector["MA20"] > latest_sector["MA60"]
)

sector_turning_weak = (
    latest_sector["收盘"] < latest_sector["MA20"]
    and latest_sector["MA20"] < latest_sector["MA60"]
)

# ================= 减仓判断 =================
allow_reduce = True
reason = []

if latest["收盘"] <= COST and not ALLOW_NEGATIVE:
    allow_reduce = False
    reason.append("未正收益，防守模式未开启")

if latest["收盘"] < latest["MA20"]:
    allow_reduce = False
    reason.append("个股跌破 MA20")

if stock_signal_count < 2:
    allow_reduce = False
    reason.append("个股信号不足")

# 板块强制修正
if sector_turning_weak:
    reason.append("券商板块进入转弱区")
    if ALLOW_NEGATIVE:
        allow_reduce = True
    else:
        allow_reduce = False

# ================= 减仓比例 =================
if allow_reduce:
    reduce_pct = 0.2 if stock_signal_count == 2 else 0.3
else:
    reduce_pct = 0.0

# ================= 输出 =================
st.subheader("📌 今日一句话操作指引")
st.markdown(f"""
- 个股收盘：**{latest['收盘']:.2f}**
- 成本价：**{COST:.2f}**
- 个股信号数：**{stock_signal_count}**
- 券商板块状态：**{'强势' if sector_strong else '转弱' if sector_turning_weak else '震荡'}**
- 是否允许减仓：**{'是' if allow_reduce else '否'}**
- 建议减仓比例：**{reduce_pct*100:.0f}%**
- 备注：{"；".join(reason) if reason else "趋势健康"}
""")

# ================= 图形 =================
st.subheader("📈 个股走势（含成本 & 均线）")
fig1, ax1 = plt.subplots(figsize=(12,4))
ax1.plot(df["日期"], df["收盘"], label="收盘价")
ax1.plot(df["日期"], df["MA20"], linestyle="--", label="MA20")
ax1.plot(df["日期"], df["MA60"], linestyle="--", label="MA60")
ax1.axhline(COST, linestyle=":", label="成本价")
ax1.legend()
ax1.grid(True)
st.pyplot(fig1)

st.subheader("🏦 券商板块指数趋势（决定你能不能等）")
fig2, ax2 = plt.subplots(figsize=(12,4))
ax2.plot(sector["日期"], sector["收盘"], label="券商指数")
ax2.plot(sector["日期"], sector["MA20"], linestyle="--", label="MA20")
ax2.plot(sector["日期"], sector["MA60"], linestyle="--", label="MA60")
ax2.legend()
ax2.grid(True)
st.pyplot(fig2)

st.caption(f"更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
