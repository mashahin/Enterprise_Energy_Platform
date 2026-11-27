import pandas as pd

def validate_customers(df):
    required = ["customer_id", "account_id"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    clean = df.copy()
    clean["customer_id"] = clean["customer_id"].astype("string").str.strip()
    clean["account_id"] = clean["account_id"].astype("string").str.strip()
    valid = clean["customer_id"].notna() & clean["account_id"].notna()
    valid &= clean["customer_id"].ne("") & clean["account_id"].ne("")
    return clean.loc[valid].copy(), clean.loc[~valid].copy()

def validate_meter_readings(df):
    required = ["meter_id", "reading_timestamp", "consumption_kwh"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    clean = df.copy()
    clean["meter_id"] = clean["meter_id"].astype("string").str.strip()
    clean["reading_timestamp"] = pd.to_datetime(
        clean["reading_timestamp"], errors="coerce", utc=True
    )
    clean["consumption_kwh"] = pd.to_numeric(
        clean["consumption_kwh"], errors="coerce"
    )
    valid = clean["meter_id"].notna() & clean["meter_id"].ne("")
    valid &= clean["reading_timestamp"].notna()
    valid &= clean["consumption_kwh"].notna() & clean["consumption_kwh"].ge(0)
    return clean.loc[valid].copy(), clean.loc[~valid].copy()
