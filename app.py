import streamlit as st
import pandas as pd
import plotly.express as px
from engine import parse_eredes_csv, apply_tariff, calculate_summary, parse_excel

st.set_page_config(page_title="Electricity Plan Optimizer", layout="wide")
st.title("⚡ Electricity Plan Optimizer")

st.markdown("""
Welcome! Upload your E-REDES consumption CSV data on the left to get started. 
You can then configure different plans to simulate your total monthly or annual bill.
""")

# --- Sidebar ---
st.sidebar.header("1. Upload Data")
file_type = st.sidebar.radio("Input Format", ["E-REDES (CSV)", "Excel (.xlsx)"])

if file_type == "E-REDES (CSV)":
    uploaded_file = st.sidebar.file_uploader("Upload CSV", type=['csv'])
else:
    uploaded_file = st.sidebar.file_uploader("Upload Excel", type=['xlsx'])

if uploaded_file is not None:
    if file_type == "E-REDES (CSV)":
        file_content = uploaded_file.getvalue().decode("utf-8")
        with st.spinner("Parsing E-REDES Data... can take a few seconds for large files."):
            df = parse_eredes_csv(file_content)
    else:
        with st.spinner("Parsing Excel Data..."):
            df = parse_excel(uploaded_file)
        
    if df.empty:
        st.error("No valid data found or pending format configuration.")
        st.stop()
        
    canals = df['Canal'].unique()
    st.sidebar.header("2. Data Selection")
    
    st.sidebar.write("Which Canal code represents your Grid Consumption?")
    selected_canal = st.sidebar.selectbox("Canal Code", canals)
    
    df_filtered = df[df['Canal'] == selected_canal].copy()
    
    if df_filtered.empty:
        st.error("No data found for this canal.")
        st.stop()

    st.sidebar.header("3. Plan Setup")
    fixed_daily_cost = st.sidebar.number_input("Fixed Daily Cost (€/day)", min_value=0.0, value=0.50, step=0.05)
    
    st.sidebar.subheader("Tariff Periods")
    num_periods = st.sidebar.radio("Number of rates in your plan", [1, 2, 3], index=0)
    
    tariff_rules = []
    
    for i in range(num_periods):
        with st.sidebar.expander(f"Period {i+1} Configuration", expanded=(i==0)):
            name = st.text_input(f"Name (e.g. Vazio)", value=f"Period {i+1}", key=f"name_{i}")
            price = st.number_input(f"Price (€/kWh)", value=0.1500, format="%.4f", step=0.0100, key=f"price_{i}")
            
            if num_periods > 1:
                applies_weekday = st.checkbox("Applies to Weekdays", value=True, key=f"wd_{i}")
                applies_weekend = st.checkbox("Applies to Weekends", value=True, key=f"we_{i}")
                
                col1, col2 = st.columns(2)
                start_time = col1.time_input("Start Time", value=pd.to_datetime("08:00").time(), key=f"start_{i}")
                end_time = col2.time_input("End Time", value=pd.to_datetime("22:00").time(), key=f"end_{i}")
                
                start_str = start_time.strftime("%H:%M")
                end_str = end_time.strftime("%H:%M")
                
                tariff_rules.append({
                    'name': name, 'price': price,
                    'applies_to_weekday': applies_weekday,
                    'applies_to_weekend': applies_weekend,
                    'start_time': start_str, 'end_time': end_str
                })
            else:
                tariff_rules.append({
                    'name': name, 'price': price,
                    'applies_to_weekday': True,
                    'applies_to_weekend': True,
                    'start_time': '00:00', 'end_time': '24:00'
                })

    # --- Engine Calculation ---
    df_calc = apply_tariff(df_filtered, tariff_rules)
    
    uncategorized = df_calc[df_calc['Period'] == 'Uncategorized']
    if not uncategorized.empty:
        st.warning(f"⚠️ {len(uncategorized)} readings (intervals) did not match your period rules and were treated as €0.00. Please make sure your start and end times cover full 24h ranges!")
        with st.expander("View Uncategorized Data"):
            st.write("Here is the raw data that slipped through your time filters:")
            st.dataframe(uncategorized[['Datetime', 'time_str', 'is_weekend', 'Value']])

    summary = calculate_summary(df_calc, fixed_daily_cost)
    
    # --- Dashboard UI ---
    st.divider()
    st.subheader("Plan Simulation Results")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Estimated Cost", f"€{summary['total_cost']:.2f}")
    col2.metric("Total Consumption", f"{summary['total_consumption']:.2f} kWh")
    col3.metric("Duration Analyzed", f"{summary['duration_days']} days")
    
    st.subheader("Cost Breakdown")
    colA, colB = st.columns(2)
    
    summary_df = summary['breakdown']

    fixed_row = pd.DataFrame([{'Period': 'Fixed Cost', 'Value': 0.0, 'Cost': summary['total_fixed_cost']}])
    chart_df = pd.concat([summary_df, fixed_row], ignore_index=True)
    
    fig_pie = px.pie(chart_df, values='Cost', names='Period', title="Cost by Category", hole=0.3)
    colA.plotly_chart(fig_pie, use_container_width=True)
    
    fig_bar = px.bar(summary_df, x='Period', y='Value', title="Consumption (kWh) by Period", text_auto='.2f')
    colB.plotly_chart(fig_bar, use_container_width=True)
    
    st.subheader("Consumption Overview Over Time")
    st.write("Aggregated daily usage and cost:")
    df_daily = df_calc.groupby(df_calc['Datetime'].dt.date).agg({'Value': 'sum', 'Cost': 'sum'}).reset_index()
    
    # Let's plot Daily Consumption in kWh
    fig_line_kwh = px.bar(df_daily, x='Datetime', y='Value', title="Daily Consumption (kWh)")
    fig_line_kwh.update_layout(xaxis_title="Date", yaxis_title="Sum of kWh")
    st.plotly_chart(fig_line_kwh, use_container_width=True)

else:
    st.info("👈 Upload your file over there to see the magic!")
