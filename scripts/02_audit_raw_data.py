import pandas as pd

# Load raw datasets
orders = pd.read_csv('../data_raw/fact_orders_raw.csv')
products = pd.read_csv('../data_raw/dim_products.csv')
stores = pd.read_csv('../data_raw/dim_dark_stores.csv')
customers = pd.read_csv('../data_raw/dim_customers.csv')

print("=== QUICK-COMMERCE RAW DATA AUDIT ===\n")

# 1. Row counts
print(f"Total Raw Orders: {len(orders):,}")

# 2. Exact duplicate check
dup_count = orders.duplicated().sum()
print(f"Duplicate Rows Found: {dup_count}")

# 3. Missing values check
print("\n--- Missing Values per Column ---")
print(orders.isnull().sum()[orders.isnull().sum() > 0])

# 4. Whitespace / Referential Integrity check (Store IDs not matching Dim_DarkStores)
unmatched_stores = orders[~orders['Dark_Store_ID'].isin(stores['Dark_Store_ID'])]
print(f"\nOrders with Unmatched Dark_Store_IDs (whitespace issue): {len(unmatched_stores):,}")

# 5. Mixed Date Format check
standard_dates = pd.to_datetime(orders['Order_Timestamp'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
non_standard_count = standard_dates.isnull().sum()
print(f"Rows with Non-Standard Timestamp Format (DD/MM/YYYY): {non_standard_count:,}")

# 6. Quick Summary Stats
print("\n--- Numerical Summary (Raw) ---")
print(orders[['Quantity', 'Discount_Pct', 'Delivery_Mins']].describe().round(2))
print(orders[['Quantity', 'Discount_Pct', 'Delivery_Mins']].describe().round(2))