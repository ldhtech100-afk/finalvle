from data_loader import fetch_data, process_data
import pandas as pd

def main():
    print("Fetching data...")
    df = fetch_data()
    print(f"Fetched raw data shape: {df.shape}")
    if df.empty:
        print("No data fetched!")
        return

    print("Processing data...")
    df_long = process_data(df)
    print(f"Processed data shape: {df_long.shape}")
    print("Columns:", df_long.columns)
    print("Sample data:")
    print(df_long.head())
    
    # Check date range
    print("Date Range:", df_long['Date'].min(), "to", df_long['Date'].max())
    
    # Check Unique SDMs
    print("Unique SDMs:", df_long['SDM'].unique())

if __name__ == "__main__":
    main()
