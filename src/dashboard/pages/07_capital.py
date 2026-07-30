import streamlit as st
import plotly.express as px
import pandas as pd
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Capital Allocation | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("💰 Capital Allocation Map")

@st.cache_data(ttl=600)
def load_capital_data():
    try:
        df = pd.read_csv('output/capital_allocation.csv')
        return df
    except Exception:
        return pd.DataFrame()

df = load_capital_data()

if df.empty:
    st.error("capital_allocation.csv not found. Please run the analytics engine first.")
    st.stop()

# Get latest entry per company
if 'year' in df.columns:
    df_latest = df.sort_values('year').groupby('company_id').last().reset_index()
else:
    df_latest = df.copy()

pattern_counts = df_latest.groupby('pattern_label')['company_id'].count().reset_index()
pattern_counts.columns = ['Pattern', 'Companies']

# --- Treemap ---
st.markdown("### 🗺️ Capital Allocation Treemap")
fig_tree = px.treemap(
    df_latest,
    path=['pattern_label', 'company_id'],
    color='pattern_label',
    color_discrete_sequence=px.colors.qualitative.Set2,
    title="92 Companies grouped by Capital Allocation Pattern"
)
fig_tree.update_traces(textinfo='label+value')
fig_tree.update_layout(height=550)
st.plotly_chart(fig_tree, use_container_width=True)

# --- Pattern detail on click (using selectbox as proxy) ---
st.markdown("### 🔍 View Companies by Pattern")
selected_pattern = st.selectbox("Select a Capital Allocation Pattern:", df_latest['pattern_label'].unique().tolist())
filtered = df_latest[df_latest['pattern_label'] == selected_pattern]

st.markdown(f"**{len(filtered)} companies** follow the **{selected_pattern}** pattern:")
st.dataframe(filtered[['company_id', 'pattern_label'] + ([c for c in ['cfo_sign', 'cfi_sign', 'cff_sign'] if c in filtered.columns])],
             use_container_width=True, hide_index=True)

# --- Pattern Distribution ---
st.markdown("### 📊 Pattern Distribution")
fig_bar = px.bar(pattern_counts.sort_values('Companies', ascending=True),
                  x='Companies', y='Pattern', orientation='h',
                  color='Companies', color_continuous_scale='Viridis')
fig_bar.update_layout(height=350, margin=dict(t=10))
st.plotly_chart(fig_bar, use_container_width=True)
