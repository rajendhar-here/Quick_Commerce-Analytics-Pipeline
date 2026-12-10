import os
import numpy as np
import pandas as pd

# Set seed for reproducibility
np.random.seed(42)
os.makedirs("../data_raw", exist_ok=True)

# 1. Dim_DarkStores (25 Stores across 4 Indian Metro Cities)
cities = ['Hyderabad', 'Bengaluru', 'Mumbai', 'Delhi NCR']
zones = ['North', 'South', 'East', 'West', 'Central']
stores = []
for i in range(1, 26):
    city = cities[i % 4]
    stores.append({
        'Dark_Store_ID': f'DS_{i:03d}',
        'City': city,
        'Zone': np.random.choice(zones),
        'Monthly_Rent_INR': np.random.randint(85000, 220000),
        'Rider_Base_Pay_INR': np.random.choice([35, 40, 45, 50])
    })
df_stores = pd.DataFrame(stores)

# 2. Dim_Products (120 SKUs)
categories = {
    'Dairy & Breakfast': (40, 180, 0.78, 'Cold Chain'),
    'Fresh Produce': (25, 150, 0.72, 'Cold Chain'),
    'Snacks & Beverages': (20, 250, 0.68, 'Ambient'),
    'Personal Care': (90, 650, 0.58, 'Ambient')
}
products = []
for i in range(1, 121):
    cat = np.random.choice(list(categories.keys()))
    low, high, cogs_ratio, storage = categories[cat]
    mrp = round(np.random.uniform(low, high), 0)
    cogs = round(mrp * np.random.uniform(cogs_ratio - 0.05, cogs_ratio + 0.05), 2)
    products.append({
        'SKU_ID': f'SKU_{i:04d}',
        'Category': cat,
        'MRP_INR': mrp,
        'COGS_INR': cogs,
        'Storage_Type': storage
    })
df_products = pd.DataFrame(products)

# 3. Dim_Customers (12,000 Customers)
channels = ['Instagram Ads', 'Google Search', 'Organic', 'Referral']
signup_dates = pd.date_range('2025-06-01', '2026-05-31', freq='D')
df_customers = pd.DataFrame({
    'Customer_ID': [f'CUST_{i:05d}' for i in range(1, 12001)],
    'Acquisition_Channel': np.random.choice(channels, 12000, p=[0.35, 0.25, 0.25, 0.15]),
    'Signup_Date': np.random.choice(signup_dates, 12000),
    'Prime_Member': np.random.choice(['Yes', 'No'], 12000, p=[0.30, 0.70])
})

# 4. Fact_Orders (60,000 Rows + Intentional Data Messiness)
n_orders = 60000
order_timestamps = pd.to_datetime('2026-01-01') + pd.to_timedelta(
    np.random.randint(0, 180 * 24 * 60, size=n_orders), unit='m'
)

df_orders = pd.DataFrame({
    'Order_ID': [f'ORD_{i:06d}' for i in range(1, n_orders + 1)],
    'Order_Timestamp': order_timestamps.strftime('%Y-%m-%d %H:%M:%S'),
    'Customer_ID': np.random.choice(df_customers['Customer_ID'], n_orders),
    'SKU_ID': np.random.choice(df_products['SKU_ID'], n_orders),
    'Dark_Store_ID': np.random.choice(df_stores['Dark_Store_ID'], n_orders),
    'Quantity': np.random.choice([1, 2, 3, 4, 5], n_orders, p=[0.50, 0.25, 0.15, 0.07, 0.03]),
    'Discount_Pct': np.random.choice([0, 5, 10, 15, 20, np.nan], n_orders, p=[0.40, 0.20, 0.15, 0.10, 0.05, 0.10]),
    'Delivery_Mins': np.random.normal(loc=13.5, scale=4.2, size=n_orders).round(1),
    'Order_Status': np.random.choice(['Delivered', 'Cancelled', 'Returned'], n_orders, p=[0.91, 0.06, 0.03])
})

# Clip unrealistic negative delivery times
df_orders['Delivery_Mins'] = df_orders['Delivery_Mins'].clip(lower=4.0)

# --- INJECT REAL-WORLD MESSINESS FOR DAY 2 CLEANING ---
# A. Missing delivery times (~4% nulls)
null_idx = np.random.choice(df_orders.index, size=2400, replace=False)
df_orders.loc[null_idx, 'Delivery_Mins'] = np.nan

# B. Mixed date formats (~15% formatted as DD/MM/YYYY HH:MM)
date_idx = np.random.choice(df_orders.index, size=9000, replace=False)
df_orders.loc[date_idx, 'Order_Timestamp'] = pd.to_datetime(
    df_orders.loc[date_idx, 'Order_Timestamp']
).dt.strftime('%d/%m/%Y %H:%M')

# C. Stray whitespace in Store IDs
space_idx = np.random.choice(df_orders.index, size=1500, replace=False)
df_orders.loc[space_idx, 'Dark_Store_ID'] = " " + df_orders.loc[space_idx, 'Dark_Store_ID'] + " "

# D. 350 duplicate rows
duplicates = df_orders.sample(n=350, random_state=42)
df_orders = pd.concat([df_orders, duplicates], ignore_index=True)

# Save all raw files
df_stores.to_csv('../data_raw/dim_dark_stores.csv', index=False)
df_products.to_csv('../data_raw/dim_products.csv', index=False)
df_customers.to_csv('../data_raw/dim_customers.csv', index=False)
df_orders.to_csv('../data_raw/fact_orders_raw.csv', index=False)

print(f"- fact_orders_raw.csv: {len(df_orders):,} rows")
print(f"- dim_products.csv: {len(df_products):,} rows")
print(f"- dim_dark_stores.csv: {len(df_stores):,} rows")
print(f"- dim_customers.csv: {len(df_customers):,} rows")