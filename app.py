import streamlit as st
import pandas as pd
import plotly.express as px
import datetime
from data_loader import fetch_data, process_data

st.set_page_config(page_title="VLE Performance Dashboard", layout="wide")

@st.cache_data(ttl=300)
def load_data():
    raw_df = fetch_data()
    df = process_data(raw_df)
    return df

try:
    with st.spinner("Loading data..."):
        df = load_data()
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

if df.empty:
    st.warning("No data available.")
    st.stop()

# Sidebar
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["DC Dashboard", "SDM Dashboard", "SMO Dashboard"])

# Date Selection
# Get min/max dates from data
if not df['Date'].dropna().empty:
    min_date = df['Date'].min().date()
    max_date = df['Date'].max().date()
else:
    min_date = datetime.date.today()
    max_date = datetime.date.today()

default_date = datetime.date.today()

# Adjust default date to be within range if possible
if default_date < min_date:
    default_date = min_date
elif default_date > max_date:
    default_date = max_date

st.sidebar.markdown("---")
st.sidebar.header("Filters")
selected_date = st.sidebar.date_input("Select Date", default_date, min_value=min_date, max_value=max_date)
selected_datetime = pd.Timestamp(selected_date)

# Helper functions
def get_week_data(df, date):
    # ISO Week
    # start of week (Monday)
    start = date - pd.Timedelta(days=date.weekday())
    end = start + pd.Timedelta(days=6)
    return df[(df['Date'] >= start) & (df['Date'] <= end)]

def get_month_data(df, date):
    return df[(df['Date'].dt.month == date.month) & (df['Date'].dt.year == date.year)]

def get_top_bottom(sub_df, group_cols, metric_col, n=3, asc=False):
    if sub_df.empty:
        return pd.DataFrame()
    # Group by VLE
    grouped = sub_df.groupby(group_cols)[metric_col].sum().reset_index()
    sorted_df = grouped.sort_values(by=metric_col, ascending=asc).head(n)
    return sorted_df

# DC Dashboard
if page == "DC Dashboard":
    st.title("DC Dashboard")
    
    # Time Filters
    df_today = df[df['Date'] == selected_datetime]
    df_week = get_week_data(df, selected_datetime)
    df_month = get_month_data(df, selected_datetime)
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    
    total_today = df_today['Cards Issued Clean'].sum()
    total_week = df_week['Cards Issued Clean'].sum()
    total_month = df_month['Cards Issued Clean'].sum()
    
    col1.metric(f"Cards Issued ({selected_date})", int(total_today))
    col2.metric("Cards Issued (This Week)", int(total_week))
    col3.metric("Cards Issued (This Month)", int(total_month))
    
    st.markdown("---")
    
    # SDM Performance
    sdm_stats = df.groupby('SDM')['Cards Issued Clean'].sum().reset_index().sort_values(by='Cards Issued Clean', ascending=False)
    
    best_sdm = sdm_stats.iloc[0] if not sdm_stats.empty else None
    worst_sdm = sdm_stats.iloc[-1] if not sdm_stats.empty else None
    
    c1, c2 = st.columns(2)
    if best_sdm is not None:
        c1.success(f"🏆 Best Performing SDM (Total): **{best_sdm['SDM']}** ({int(best_sdm['Cards Issued Clean'])} cards)")
    if worst_sdm is not None:
        c2.error(f"⚠️ Lowest Performing SDM (Total): **{worst_sdm['SDM']}** ({int(worst_sdm['Cards Issued Clean'])} cards)")

    st.markdown("---")
    st.subheader("Drill Down: VLE Reporting Status (Today)")
    
    # Drill Down Logic
    drill_df = df[df['Date'] == selected_datetime]
    
    if drill_df.empty:
        st.info("No data for selected date.")
    else:
        # Group by SDM
        sdms = drill_df['SDM'].unique()
        
        for sdm in sdms:
            sdm_data = drill_df[drill_df['SDM'] == sdm]
            not_filled_sdm = sdm_data[~sdm_data['Filled Form']]
            count_sdm = len(not_filled_sdm)
            
            with st.expander(f"📍 {sdm} : {count_sdm} VLEs Not Filled Form"):
                # Group by SMO inside this SDM
                smos = sdm_data['SMO Name'].unique()
                for smo in smos:
                    smo_data = sdm_data[sdm_data['SMO Name'] == smo]
                    not_filled_smo = smo_data[~smo_data['Filled Form']]
                    count_smo = len(not_filled_smo)
                    
                    st.markdown(f"**🏥 {smo} : {count_smo} VLEs Not Filled Form**")
                    if count_smo > 0:
                        display_cols = ['VLE Name', 'VLE Contact Number']
                        st.dataframe(not_filled_smo[display_cols], hide_index=True)
                    else:
                        st.caption("All VLEs filled the form!")
                    st.divider()
        
    # Graph
    st.subheader("SDM Performance Overview")
    if not sdm_stats.empty:
        fig = px.bar(sdm_stats, x='SDM', y='Cards Issued Clean', title="Total Cards Issued by SDM", color='Cards Issued Clean', text='Cards Issued Clean')
        st.plotly_chart(fig, use_container_width=True)
    
    # Tables
    st.subheader("Top & Bottom Performers (VLEs)")
    
    tab1, tab2, tab3 = st.tabs(["Specific Date", "Specific Week", "Overall"])
    
    vle_cols = ['VLE Name', 'SDM', 'SMO Name', 'VLE Contact Number']
    
    with tab1:
        st.caption(f"Date: {selected_date}")
        c1, c2 = st.columns(2)
        top_today = get_top_bottom(df_today, vle_cols, 'Cards Issued Clean', 3, False)
        bottom_today = get_top_bottom(df_today, vle_cols, 'Cards Issued Clean', 3, True) 
        
        c1.write("**Top 3 VLEs (Today)**")
        c1.dataframe(top_today, hide_index=True)
        
        c2.write("**Bottom 3 VLEs (Today)**")
        c2.dataframe(bottom_today, hide_index=True)

    with tab2:
        st.caption(f"Week of: {selected_date}")
        c1, c2 = st.columns(2)
        top_week = get_top_bottom(df_week, vle_cols, 'Cards Issued Clean', 3, False)
        bottom_week = get_top_bottom(df_week, vle_cols, 'Cards Issued Clean', 3, True)
        
        c1.write("**Top 3 VLEs (Week)**")
        c1.dataframe(top_week, hide_index=True)
        
        c2.write("**Bottom 3 VLEs (Week)**")
        c2.dataframe(bottom_week, hide_index=True)
        
    with tab3:
        st.caption("All Time (in data)")
        c1, c2 = st.columns(2)
        top_total = get_top_bottom(df, vle_cols, 'Cards Issued Clean', 3, False)
        bottom_total = get_top_bottom(df, vle_cols, 'Cards Issued Clean', 3, True)
        
        c1.write("**Top 3 VLEs (Overall)**")
        c1.dataframe(top_total, hide_index=True)
        
        c2.write("**Bottom 3 VLEs (Overall)**")
        c2.dataframe(bottom_total, hide_index=True)

elif page == "SDM Dashboard":
    st.title("SDM Dashboard")
    
    sdm_list = df['SDM'].unique()
    selected_sdm = st.selectbox("Select SDM", sdm_list)
    
    sdm_df = df[df['SDM'] == selected_sdm]
    
    # Calculate Metrics for Today
    sdm_df_today = sdm_df[sdm_df['Date'] == selected_datetime]
    
    if sdm_df_today.empty:
        st.info(f"No data available for {selected_date}")
        # Still show overall tables
    else:
        not_filled_count = (~sdm_df_today['Filled Form']).sum()
        total_vles = len(sdm_df_today)
        
        c1, c2 = st.columns(2)
        c1.metric("VLEs Not Filling Form (Today)", int(not_filled_count), help=f"Out of {total_vles} VLEs")
        
        # List of VLEs not filling form
        not_filled_vles = sdm_df_today[~sdm_df_today['Filled Form']][['VLE Name', 'VLE Contact Number', 'SMO Name']]
        
        with st.expander("See List of VLEs Not Filling Form (Today)"):
            st.dataframe(not_filled_vles, hide_index=True)
            
    # Tables
    st.subheader("Performance Tables")
    tab1, tab2, tab3 = st.tabs(["Specific Date", "Specific Week", "Overall"])
    
    vle_cols = ['VLE Name', 'SMO Name', 'VLE Contact Number']
    
    with tab1:
        st.caption(f"Date: {selected_date}")
        if not sdm_df_today.empty:
            c1, c2 = st.columns(2)
            # Top 3
            top_today = get_top_bottom(sdm_df_today, vle_cols, 'Cards Issued Clean', 3, False)
            bottom_today = get_top_bottom(sdm_df_today, vle_cols, 'Cards Issued Clean', 3, True)
            c1.write("Top 3 (Today)")
            c1.dataframe(top_today, hide_index=True)
            c2.write("Bottom 3 (Today)")
            c2.dataframe(bottom_today, hide_index=True)
        else:
            st.write("No data for date.")

    with tab2:
        st.caption(f"Week of: {selected_date}")
        sdm_df_week = get_week_data(sdm_df, selected_datetime)
        if not sdm_df_week.empty:
            c1, c2 = st.columns(2)
            top_week = get_top_bottom(sdm_df_week, vle_cols, 'Cards Issued Clean', 3, False)
            bottom_week = get_top_bottom(sdm_df_week, vle_cols, 'Cards Issued Clean', 3, True)
            c1.write("Top 3 (Week)")
            c1.dataframe(top_week, hide_index=True)
            c2.write("Bottom 3 (Week)")
            c2.dataframe(bottom_week, hide_index=True)
        else:
            st.write("No data for week.")

    with tab3:
        st.caption("All Time")
        c1, c2 = st.columns(2)
        top_total = get_top_bottom(sdm_df, vle_cols, 'Cards Issued Clean', 3, False)
        bottom_total = get_top_bottom(sdm_df, vle_cols, 'Cards Issued Clean', 3, True)
        c1.write("Top 3 (Overall)")
        c1.dataframe(top_total, hide_index=True)
        c2.write("Bottom 3 (Overall)")
        c2.dataframe(bottom_total, hide_index=True)

elif page == "SMO Dashboard":
    st.title("SMO Dashboard")
    
    # Create unique list of SMOs
    smo_list = df[['SMO Name', 'SDM']].drop_duplicates()
    smo_options = [f"{row['SMO Name']} ({row['SDM']})" for _, row in smo_list.iterrows()]
    selected_smo_str = st.selectbox("Select SMO", smo_options)
    
    # Parse selection
    if selected_smo_str:
        selected_smo_name = selected_smo_str.split(" (")[0]
        # Handle cases where name might contain parenthesis? Assuming standard format.
        # Safer: rsplit
        selected_smo_name = selected_smo_str.rsplit(" (", 1)[0]
        selected_smo_sdm = selected_smo_str.rsplit(" (", 1)[1][:-1]
        
        smo_df = df[(df['SMO Name'] == selected_smo_name) & (df['SDM'] == selected_smo_sdm)]
        
        smo_df_today = smo_df[smo_df['Date'] == selected_datetime]
        
        if smo_df_today.empty:
            st.info(f"No data available for {selected_date}")
        else:
            not_filled_count = (~smo_df_today['Filled Form']).sum()
            total_vles = len(smo_df_today)
            
            st.metric("VLEs Not Filling Form (Today)", int(not_filled_count), help=f"Out of {total_vles} VLEs")
            
            st.subheader("VLE Performance List (Today)")
            vle_perf = smo_df_today[['VLE Name', 'VLE Contact Number', 'Cards Issued Clean', 'Filled Form']]
            st.dataframe(vle_perf, hide_index=True)
            
        # Tables
        st.subheader("Top & Bottom Performers")
        tab1, tab2, tab3 = st.tabs(["Specific Date", "Specific Week", "Overall"])
        
        vle_cols = ['VLE Name', 'VLE Contact Number']
        
        with tab1:
            if not smo_df_today.empty:
                top = get_top_bottom(smo_df_today, vle_cols, 'Cards Issued Clean', 3, False)
                bottom = get_top_bottom(smo_df_today, vle_cols, 'Cards Issued Clean', 3, True)
                c1, c2 = st.columns(2)
                c1.write("Top 3 (Today)")
                c1.dataframe(top, hide_index=True)
                c2.write("Bottom 3 (Today)")
                c2.dataframe(bottom, hide_index=True)
            else:
                st.write("No data for date.")
                
        with tab2:
            smo_df_week = get_week_data(smo_df, selected_datetime)
            if not smo_df_week.empty:
                top = get_top_bottom(smo_df_week, vle_cols, 'Cards Issued Clean', 3, False)
                bottom = get_top_bottom(smo_df_week, vle_cols, 'Cards Issued Clean', 3, True)
                c1, c2 = st.columns(2)
                c1.write("Top 3 (Week)")
                c1.dataframe(top, hide_index=True)
                c2.write("Bottom 3 (Week)")
                c2.dataframe(bottom, hide_index=True)
            else:
                st.write("No data for week.")
                
        with tab3:
            top = get_top_bottom(smo_df, vle_cols, 'Cards Issued Clean', 3, False)
            bottom = get_top_bottom(smo_df, vle_cols, 'Cards Issued Clean', 3, True)
            c1, c2 = st.columns(2)
            c1.write("Top 3 (Overall)")
            c1.dataframe(top, hide_index=True)
            c2.write("Bottom 3 (Overall)")
            c2.dataframe(bottom, hide_index=True)
