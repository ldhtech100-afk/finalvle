import pandas as pd
import requests
from io import StringIO
from config import BASE_URL, SDM_MAPPING
import datetime

def fetch_data():
    all_data = []
    
    for sdm, smos in SDM_MAPPING.items():
        for smo in smos:
            url = BASE_URL.format(gid=smo['gid'])
            try:
                response = requests.get(url)
                response.raise_for_status()
                # Read CSV
                content = response.text
                if not content:
                    print(f"Empty content for {sdm} - {smo['name']}")
                    continue
                    
                df = pd.read_csv(StringIO(content))
                
                # Basic validation to ensure it's the right sheet
                if 'VLE Name' not in df.columns:
                    print(f"Unexpected columns for {sdm} - {smo['name']}: {df.columns}")
                    continue

                # Add/Normalize metadata
                df['SDM'] = sdm
                df['SMO_Config_Name'] = smo['name'] 
                
                all_data.append(df)
            except Exception as e:
                print(f"Error fetching data for {sdm} - {smo['name']}: {e}")
                
    if not all_data:
        return pd.DataFrame()
        
    final_df = pd.concat(all_data, ignore_index=True)
    return final_df

def process_data(df):
    if df.empty:
        return df
        
    # Identify non-date columns
    # Based on inspection: Sr No, CSC ID, VLE Name, VLE Contact Number, SMO, SMO Name
    # And the ones we added: SDM, SMO_Config_Name
    
    # We want to keep these as identifiers
    base_id_vars = ['Sr No', 'CSC ID', 'VLE Name', 'VLE Contact Number', 'SMO', 'SMO Name', 'SDM', 'SMO_Config_Name']
    
    # Filter id_vars that actually exist in df
    existing_id_vars = [c for c in base_id_vars if c in df.columns]
    
    # The rest are date columns
    # We should exclude any Unnamed columns if they exist
    value_vars = [c for c in df.columns if c not in existing_id_vars and not str(c).startswith('Unnamed')]
    
    # Melt
    df_long = df.melt(id_vars=existing_id_vars, value_vars=value_vars, var_name='Date_Str', value_name='Cards Issued')
    
    # Ensure ID columns are strings (remove .0 if present)
    for col in ['CSC ID', 'VLE Contact Number']:
        if col in df_long.columns:
            df_long[col] = df_long[col].astype(str).str.replace(r'\.0$', '', regex=True)

    # Clean 'Cards Issued'
    # Convert to numeric, errors='coerce' turns empty strings/garbage to NaN
    df_long['Cards Issued'] = pd.to_numeric(df_long['Cards Issued'], errors='coerce')
    
    # Determine 'Filled Form'
    # If NaN, then False.
    df_long['Filled Form'] = df_long['Cards Issued'].notna()
    
    # Fill NaN with 0 for calculations of sums
    df_long['Cards Issued Clean'] = df_long['Cards Issued'].fillna(0)
    
    # Parse Dates
    # Format "26 Jan", "27 Jan". Assuming current year (2025).
    current_year = datetime.datetime.now().year
    
    def parse_date(date_str):
        try:
            # specific fix for header typos if any, but let's assume standard format "D Mon" or "DD Mon"
            # We strip whitespace
            date_str = str(date_str).strip()
            dt = datetime.datetime.strptime(f"{date_str} {current_year}", "%d %b %Y")
            return dt
        except:
            return pd.NaT

    df_long['Date'] = df_long['Date_Str'].apply(parse_date)
    
    # Filter out rows where Date parsing failed (maybe extra columns)
    df_long = df_long.dropna(subset=['Date'])
    
    return df_long
