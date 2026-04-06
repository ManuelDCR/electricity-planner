import pandas as pd
import datetime

def parse_eredes_csv(file_content_string):
    """
    Parses the semicolon-delimited E-REDES CSV format.
    Format: CPE;Canal;Unidade;Data(AAAAMMDD);Indicador;HHMM|Valor|Estado;...
    Returns a normalized DataFrame.
    """
    lines = file_content_string.splitlines()
    data = []
    
    for line in lines:
        if not line.startswith("PT"):
            continue
        
        parts = line.strip().split(';')
        if len(parts) < 6:
            continue
            
        cpe = parts[0]
        canal = parts[1]
        unidade = parts[2]
        data_str = parts[3] # YYYYMMDD
        indicador = parts[4]
        
        readings = parts[5:]
        
        for r in readings:
            if not r:
                continue
            r_parts = r.split('|')
            if len(r_parts) >= 2:
                hhmm = r_parts[0]
                try:
                    valor = float(r_parts[1].replace(',', '.'))
                except ValueError:
                    valor = 0.0
                estado = r_parts[2] if len(r_parts) > 2 else ""
                
                data.append({
                    'CPE': cpe,
                    'Canal': canal,
                    'Date': data_str,
                    'Time_HHMM': hhmm,
                    'Value': valor,
                    'Status': estado
                })
                
    df = pd.DataFrame(data)
    
    if df.empty:
        return df

    def parse_datetime(row):
        date_str = row['Date']
        time_str = row['Time_HHMM']
        
        try:
            year, month, day = int(date_str[:4]), int(date_str[4:6]), int(date_str[6:8])
            if time_str == '2400':
                dt = datetime.datetime(year, month, day) + datetime.timedelta(days=1)
                return pd.Timestamp(dt)
            else:
                hour = int(time_str[:2])
                minute = int(time_str[2:])
                return pd.Timestamp(year=year, month=month, day=day, hour=hour, minute=minute)
        except Exception:
            return pd.NaT

    df['Datetime'] = df.apply(parse_datetime, axis=1)
    df = df.sort_values('Datetime').reset_index(drop=True)
    return df

def parse_excel(uploaded_file):
    """
    Parses the provided Excel format.
    Dynamically skips arbitrary header metadata until it finds 'Data' and 'Hora'.
    """
    import streamlit as st
    import datetime
    
    try:
        raw_df = pd.read_excel(uploaded_file, engine='openpyxl', header=None)
        
        header_row_idx = None
        metadata_cpe = 'Unknown'
        
        # Scan for metadata and the actual header row
        for idx, row in raw_df.iterrows():
            vals = [str(x).strip() for x in row.values if pd.notna(x)]
            if 'Data' in vals and 'Hora' in vals:
                header_row_idx = idx
            
            row_list = list(row.values)
            if 'CPE' in row_list:
                cpe_idx = row_list.index('CPE')
                if cpe_idx + 1 < len(row_list) and pd.notna(row_list[cpe_idx+1]):
                    metadata_cpe = str(row_list[cpe_idx+1]).strip()
            
            # Since both can be found, let's break only if we found header and checked for CPE
            # Actually, usually CPE is above headers. We'll scan everything up to the headers + 1.
            if header_row_idx is not None and idx > header_row_idx:
                break

        if header_row_idx is None:
            st.error("Excel file must contain a row with 'Data' and 'Hora'.")
            return pd.DataFrame()
            
        header_row = raw_df.iloc[header_row_idx]
        raw_df = raw_df.iloc[header_row_idx+1:].reset_index(drop=True)
        raw_df.columns = [str(c).strip() for c in header_row.values]
        
        # Cleanup column names
        raw_df = raw_df.loc[:, ~raw_df.columns.isin(['nan', 'None', '', 'NaN'])]
        
    except Exception as e:
        st.error(f"Failed to read Excel file: {e}")
        return pd.DataFrame()

    def make_datetime(row):
        try:
            d = row['Data']
            t = row['Hora']
            
            # Parse Date
            if isinstance(d, pd.Timestamp) or isinstance(d, datetime.datetime):
                year, month, day = d.year, d.month, d.day
            else:
                d_str = str(d).replace('/', '').replace('-', '').strip()
                year, month, day = int(d_str[:4]), int(d_str[4:6]), int(d_str[6:8])
                
            # Parse Time
            if isinstance(t, datetime.time):
                hour, minute = t.hour, t.minute
            else:
                t_str = str(t).replace(':', '').strip().zfill(4)
                if t_str == '2400':
                    dt = datetime.datetime(year, month, day) + datetime.timedelta(days=1)
                    return pd.Timestamp(dt), dt.strftime('%Y%m%d'), '2400'
                else:
                    hour, minute = int(t_str[:2]), int(t_str[2:])
                    
            ts = pd.Timestamp(year=year, month=month, day=day, hour=hour, minute=minute)
            return ts, ts.strftime('%Y%m%d'), f"{hour:02d}{minute:02d}"
        except Exception:
            return pd.NaT, "", ""

    parsed = raw_df.apply(make_datetime, axis=1)
    raw_df['Datetime'] = [x[0] for x in parsed]
    raw_df['Date_str'] = [x[1] for x in parsed]
    raw_df['Time_str'] = [x[2] for x in parsed]
    
    raw_df = raw_df.dropna(subset=['Datetime'])
    
    # Identify value columns (all columns that aren't metadata or "Estado" arrays)
    skip_cols = ['Contador', 'Data', 'Hora', 'Datetime', 'Date_str', 'Time_str']
    value_cols = [c for c in raw_df.columns if c not in skip_cols and 'Estado' not in str(c)]

    id_vars = ['Contador', 'Date_str', 'Time_str', 'Datetime'] if 'Contador' in raw_df.columns else ['Date_str', 'Time_str', 'Datetime']
    
    melted = raw_df.melt(id_vars=id_vars, value_vars=value_cols, var_name='Canal', value_name='Value')
    
    melted.rename(columns={'Contador': 'CPE', 'Date_str': 'Date', 'Time_str': 'Time_HHMM'}, inplace=True)
    if 'CPE' not in melted.columns:
        melted['CPE'] = metadata_cpe
        
    melted['Status'] = '0'
    melted['Value'] = pd.to_numeric(melted['Value'].astype(str).str.replace(',', '.'), errors='coerce').fillna(0.0)
    
    melted = melted.sort_values('Datetime').reset_index(drop=True)
    return melted

def apply_tariff(df, tariff_rules):
    """
    df: DataFrame from parse_eredes_csv with 'Datetime' and 'Value' columns.
    tariff_rules: list of dicts.
    """
    if df.empty:
        return df

    df = df.copy()
    df['Period'] = 'Uncategorized'
    df['Price'] = 0.0

    df['is_weekend'] = df['Datetime'].dt.dayofweek >= 5
    df['time_str'] = df['Datetime'].dt.strftime('%H:%M')
    
    def get_t_mins(dt):
        if pd.isna(dt): return 0
        h, m = dt.hour, dt.minute
        if h == 0 and m == 0:
            return 1440 # 00:00 conceptually means the end of the previous 24h block
        return h * 60 + m
        
    df['t_mins'] = df['Datetime'].apply(get_t_mins)

    for rule in tariff_rules:
        name = rule['name']
        price = rule['price']
        
        # Day filtering
        mask_weekend = (df['is_weekend'] == True) if rule.get('applies_to_weekend', False) else False
        mask_weekday = (df['is_weekend'] == False) if rule.get('applies_to_weekday', True) else False
        mask_day = mask_weekend | mask_weekday
        
        start_t = rule.get('start_time', '00:00')
        end_t = rule.get('end_time', '24:00')
        
        start_h, start_m = map(int, start_t.split(':'))
        start_mins = start_h * 60 + start_m
        
        end_h, end_m = map(int, end_t.split(':'))
        end_mins = end_h * 60 + end_m
        
        # Handle 23:59 or 00:00 used by UI as pseudo-24:00
        if end_mins == 0 or end_t == '23:59':
            end_mins = 1440
            
        # Time filtering
        if start_mins < end_mins: # e.g. 08:00 to 22:00
            mask_time = (df['t_mins'] > start_mins) & (df['t_mins'] <= end_mins)
        elif start_mins > end_mins:
            # Wrap around midnight. e.g. '22:00' to '08:00'
            mask_time = (df['t_mins'] > start_mins) | (df['t_mins'] <= end_mins)
        else:
            mask_time = pd.Series(True, index=df.index)
            
        # Apply
        df.loc[mask_day & mask_time, 'Period'] = name
        df.loc[mask_day & mask_time, 'Price'] = price
        
    df['Cost'] = df['Value'] * df['Price']
    return df

def calculate_summary(df, fixed_daily_cost=0.0, available_days=0):
    """Calculates summary statistics for the dataframe."""
    total_variable_cost = df['Cost'].sum()
    total_consumption = df['Value'].sum()
    
    # If the user uploads exactly 30 days of data, we apply the fixed cost.
    # We can infer available days from the dataset range if not passed explicitly:
    if available_days <= 0 and not df.empty:
        available_days = (df['Datetime'].max() - df['Datetime'].min()).days
        # Ensure we have at least 1 day
        available_days = max(1, available_days)
        
    total_fixed_cost = fixed_daily_cost * available_days
    
    breakdown_by_period = df.groupby('Period').agg({
        'Value': 'sum',
        'Cost': 'sum'
    }).reset_index()
    
    return {
        'total_cost': total_variable_cost + total_fixed_cost,
        'total_variable_cost': total_variable_cost,
        'total_fixed_cost': total_fixed_cost,
        'total_consumption': total_consumption,
        'duration_days': available_days,
        'breakdown': breakdown_by_period
    }
