import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import sqlite3
import calendar
import base64
from io import BytesIO
from PIL import Image

# --- 1. SETTINGS & UI --- (نفس ستايلك الأصلي بدون أي تغيير)
st.set_page_config(page_title="369 ELITE V43", layout="wide")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700&family=Inter:wght@400;600&display=swap');
    .stApp { background: #05070a; color: #e6edf3; font-family: 'Inter', sans-serif; }
    .main-title { font-family: 'Orbitron'; color: #00ffcc; text-align: center; text-shadow: 0 0 20px rgba(0,255,204,0.4); padding: 10px 0; }
    
    /* Metric Dynamic Colors Fix */
    div[data-testid="stMetricDelta"] > div { font-weight: bold !important; }
    div[data-testid="stMetricDelta"] > div[data-direction="down"] { color: #ef4444 !important; } /* الأحمر للخسارة */
    div[data-testid="stMetricDelta"] > div[data-direction="up"] { color: #34d399 !important; }   /* الأخضر للربح */
    
    /* Calendar المستطيلات */
    .cal-card { border-radius: 8px; padding: 10px; text-align: center; min-height: 95px; border: 1px solid rgba(255,255,255,0.05); margin-bottom: 10px; transition: 0.3s; }
    .cal-win { background: linear-gradient(135deg, rgba(45, 101, 74, 0.5), rgba(20, 50, 40, 0.7)); border-top: 4px solid #34d399; }
    .cal-loss { background: linear-gradient(135deg, rgba(127, 45, 45, 0.5), rgba(60, 20, 20, 0.7)); border-top: 4px solid #ef4444; }
    .cal-be { background: linear-gradient(135deg, rgba(180, 130, 40, 0.5), rgba(80, 60, 20, 0.7)); border-top: 4px solid #fbbf24; }
    .cal-empty { background: #161b22; opacity: 0.3; }
    .cal-date { font-size: 0.8rem; color: #8b949e; margin-bottom: 5px; }
    .cal-pnl { font-weight: bold; font-size: 0.9rem; color: #fff; }
    .cal-count { font-size: 0.7rem; color: #00ffcc; }

    div[data-testid="stMetric"] { background: rgba(22, 27, 34, 0.7) !important; border: 1px solid #30363d !important; border-radius: 12px; }
    </style>
    """, unsafe_allow_html=True)

# --- 2. DATABASE ---
conn = sqlite3.connect('elite_v43.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS trades 
             (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, pair TEXT, 
              outcome TEXT, pnl REAL, rr REAL, balance REAL, mindset TEXT, setup TEXT, image TEXT)''')
# كود لإضافة عمود الصورة إذا لم يكن موجوداً (لتجنب ValueError)
try:
    c.execute("ALTER TABLE trades ADD COLUMN image TEXT")
except sqlite3.OperationalError:
    pass 
conn.commit()

def process_image(uploaded_file):
    if uploaded_file is not None:
        img = Image.open(uploaded_file)
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode()
    return None

# --- 3. DATA PREP ---
df = pd.read_sql_query("SELECT * FROM trades", conn)
current_balance = 0.0
daily_net_pnl = 0.0
initial_bal = 1000.0

if not df.empty:
    df['date_dt'] = pd.to_datetime(df['date'])
    df = df.sort_values(by=['date_dt', 'id']) 
    initial_bal = df['balance'].iloc[0]
    df['cum_pnl'] = df['pnl'].cumsum()
    df['equity_curve'] = initial_bal + df['cum_pnl']
    current_balance = df['equity_curve'].iloc[-1]
    today_str = datetime.now().strftime('%Y-%m-%d')
    daily_net_pnl = df[df['date'] == today_str]['pnl'].sum()

# --- 4. HEADER ---
st.markdown('<h1 class="main-title">369 TRACKER PRO</h1>', unsafe_allow_html=True)
col_eq1, col_eq2, col_eq3 = st.columns([1, 1.5, 1])
with col_eq2:
    st.metric(
        label="CURRENT EQUITY", 
        value=f"${current_balance:,.2f}", 
        delta=f"{daily_net_pnl:+.2f} USD Today", 
        delta_color="normal"
    )

# --- TABS ---
tabs = st.tabs(["🚀 TERMINAL", "📅 CALENDAR LOG", "📊 PERFORMANCE", "🧬 ANALYZERS", "📜 JOURNAL"])

# --- TAB 1: TERMINAL ---
with tabs[0]:
    c1, c2 = st.columns([1, 2.3])
    with c1:
        with st.form("entry_v43", clear_on_submit=True):
            st.markdown("### 📝 Log Trade")
            bal_in = st.number_input("Initial Balance ($)", value=initial_bal)
            d_in = st.date_input("Date", datetime.now())
            asset = st.text_input("Pair", "NAS100").upper()
            res = st.selectbox("Outcome", ["WIN", "LOSS", "BE"])
            p_val = st.number_input("P&L ($)", value=0.0)
            r_val = st.number_input("RR Ratio", value=0.0)
            setup = st.text_input("Setup").upper()
            mind = st.selectbox("Mindset", ["Focused", "Impulsive", "Revenge", "Bored"])
            img_file = st.file_uploader("Screenshot", type=['png', 'jpg', 'jpeg'])
            if st.form_submit_button("LOCK TRADE"):
                img_base = process_image(img_file)
                c.execute("INSERT INTO trades (date, pair, outcome, pnl, rr, balance, mindset, setup, image) VALUES (?,?,?,?,?,?,?,?,?)",
                          (str(d_in), asset, res, p_val, r_val, bal_in, mind, setup, img_base))
                conn.commit()
                st.rerun()
    with c2:
        if not df.empty:
            fig_eq = go.Figure()
            fig_eq.add_hline(y=initial_bal, line_dash="dash", line_color="rgba(255,255,255,0.2)")
            fig_eq.add_trace(go.Scatter(
                x=list(range(len(df))), y=df['equity_curve'],
                mode='lines+markers', line=dict(color='#00ffcc', width=3, shape='spline'),
                fill='tonexty', fillcolor='rgba(0,255,204,0.05)',
                marker=dict(size=8, color='#00ffcc', line=dict(width=1, color='#05070a')),
                name="Equity"
            ))
            fig_eq.update_layout(template="plotly_dark", height=450, title="📈 REAL-TIME ACCOUNT GROWTH",
                                transition={'duration': 500}) # Animation
            st.plotly_chart(fig_eq, use_container_width=True)

# --- TAB 2: CALENDAR LOG ---
with tabs[1]:
    if not df.empty:
        today = datetime.now()
        cal = calendar.monthcalendar(today.year, today.month)
        st.markdown(f"### 📅 {today.strftime('%B %Y')}")
        h_cols = st.columns(7)
        for i, day_name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            h_cols[i].markdown(f"<p style='text-align:center; color:#8b949e'>{day_name}</p>", unsafe_allow_html=True)
        for week in cal:
            cols = st.columns(7)
            for i, day in enumerate(week):
                if day == 0:
                    cols[i].markdown('<div class="cal-card cal-empty"></div>', unsafe_allow_html=True)
                else:
                    date_str = datetime(today.year, today.month, day).strftime('%Y-%m-%d')
                    day_df = df[df['date'] == date_str]
                    p_sum = day_df['pnl'].sum()
                    t_count = len(day_df)
                    style = "cal-empty"
                    if t_count > 0:
                        style = "cal-win" if p_sum > 0 else "cal-loss" if p_sum < 0 else "cal-be"
                    cols[i].markdown(f"""<div class="cal-card {style}"><div class="cal-date">{day}</div><div class="cal-pnl">{f"${p_sum:,.2f}" if t_count > 0 else ""}</div><div class="cal-count">{f"{t_count} Trades" if t_count > 0 else ""}</div></div>""", unsafe_allow_html=True)

# --- TAB 3: PERFORMANCE (جديد بملء الشاشة) ---
with tabs[2]:
    if not df.empty:
        w_df = df[df['pnl'] > 0]
        l_df = df[df['pnl'] < 0]
        wr = (len(w_df)/len(df))*100
        pf = w_df['pnl'].sum() / abs(l_df['pnl'].sum()) if not l_df.empty else 0
        
        # Streak
        outcomes = [1 if x > 0 else -1 if x < 0 else 0 for x in df['pnl']]
        mw, ml, cw, cl = 0, 0, 0, 0
        for r in outcomes:
            if r == 1: cw += 1; cl = 0; mw = max(mw, cw)
            elif r == -1: cl += 1; cw = 0; ml = max(ml, cl)
            
        pc1, pc2, pc3, pc4 = st.columns(4)
        pc1.metric("Win Rate", f"{wr:.1f}%")
        pc2.metric("Profit Factor", f"{pf:.2f}")
        pc3.metric("Max Win Streak", f"🔥 {mw}")
        pc4.metric("Max Loss Streak", f"💀 {ml}")
        
        st.divider()
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Avg RR", f"{df['rr'].mean():.2f}")
        sc2.metric("Best Trade", f"${df['pnl'].max():,.2f}")
        sc3.metric("Worst Trade", f"${df['pnl'].min():,.2f}")
        sc4.metric("Total Trades", len(df))

# --- TAB 4: ANALYZERS ---
with tabs[3]:
    if not df.empty:
        c_a, c_b = st.columns(2)
        with c_a: 
            fig_rr = go.Figure(data=[go.Scatter(x=list(range(len(df))), y=df['rr'], mode='lines+markers', line=dict(color='#fbbf24'))])
            fig_rr.update_layout(template="plotly_dark", title="Discipline: RR Line", transition={'duration': 500})
            st.plotly_chart(fig_rr, use_container_width=True)
        with c_b: 
            st.plotly_chart(px.bar(df.groupby('mindset')['pnl'].sum().reset_index(), x='mindset', y='pnl', title="Mindset Analysis", template="plotly_dark"), use_container_width=True)

# --- TAB 5: JOURNAL ---
with tabs[4]:
    if not df.empty:
        for idx, row in df.sort_values('id', ascending=False).iterrows():
            with st.expander(f"📔 {row['date']} | {row['pair']} | P&L: ${row['pnl']} | Setup: {row['setup']}"):
                tx_col, im_col = st.columns([1, 2])
                with tx_col:
                    st.write(f"**Outcome:** {row['outcome']} | **RR:** {row['rr']}")
                    st.write(f"**Mindset:** {row['mindset']}")
                with im_col:
                    if row['image']:
                        st.image(base64.b64decode(row['image']), use_container_width=True)
                    else: st.info("No screenshot.")
