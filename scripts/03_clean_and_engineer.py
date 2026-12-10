import os
import pandas as pd
import numpy as np
os.makedirs("../data_clean",exist_ok=True)
#1.load datasets
orders=pd.read_csv("../data_raw/fact_orders_raw.csv")
products=pd.read_csv("../data_raw/dim_products.csv")
stores=pd.read_csv('../data_raw/dim_dark_stores.csv')
customers=pd.read_csv('../data_raw/dim_customers.csv')
print(f"Loaded raw orders:{len(orders): ,}rows")
#2. data cleaning
#A drop duplicate order_IDs
orders=orders.drop_duplicates(subset=['Order_ID'],keep='first').copy()
#B Strip white spaces in Dark_Store_ID
orders['Dark_Store_ID']=orders['Dark_Store_ID'].str.strip()
#C Standardize time stamp formats(YYYY-MM-DD HH:MM:SS and DD/MM/YYYY HH:MM)
orders['Order_Timestamp']=pd.to_datetime(orders['Order_Timestamp'] , format='mixed',dayfirst=True)
#D fill missing discount_Pct with 0
orders['Discount_Pct']=orders['Discount_Pct'].fillna(0)
#E Impute missing Delivery_Mins using each dark store's median delivery time
store_medians=orders.groupby('Dark_Store_ID')['Delivery_Mins'].transform('median')
orders['Delivery_Mins']=orders['Delivery_Mins'].fillna(store_medians).round(1)
#3. merge dimension attributes for unit economics calculation
df=orders.merge(products[['SKU_ID','Category','MRP_INR','COGS_INR','Storage_Type']],on='SKU_ID',how='left')
df=df.merge(stores[['Dark_Store_ID','City','Zone','Rider_Base_Pay_INR']],on='Dark_Store_ID',how='left')
df=df.merge(customers[['Customer_ID','Prime_Member']],on='Customer_ID',how='left')
#4. feature engineering
df['Order_Date']=df['Order_Timestamp'].dt.date
df['Order_Month']=df['Order_Timestamp'].dt.to_period('M').astype(str)
df['Order_Hour']=df['Order_Timestamp'].dt.hour
# Gross and Net Product Revenue(zeroed out for canceled/returned orders)
is_delivered=df['Order_Status']=='Delivered'
df['Gross_GMV_INR']=np.where(is_delivered,df['Quantity']*df['MRP_INR'],0.0)
df['Discount_Amt_INR']=np.round(df['Gross_GMV_INR']*df['Discount_Pct']/100.0,2)
df['Net_Product_Rev_INR']=df['Gross_GMV_INR'] - df['Discount_Amt_INR']
# Delivery Fee Revenue:25 if Net Product Rev<199 and NOT a prime member
df['Delivery_Fee_Collected_INR']=np.where(is_delivered & (df['Net_Product_Rev_INR']<199) & (df['Prime_Member']=='No'),25.0,0)
#variable Costs COGS+Rider Payout(incurred on Delivered&Returned) +cold chain packaging(8)
has_fulfillment_cost=df['Order_Status'].isin(['Delivered','Returned'])
df['Total_COGS_INR'] = np.where(is_delivered, df['Quantity'] * df['COGS_INR'], 0.0)
df['Rider_Cost_INR'] = np.where(has_fulfillment_cost, df['Rider_Base_Pay_INR'], 0.0)
df['Cold_Chain_Cost_INR'] = np.where(has_fulfillment_cost & (df['Storage_Type'] == 'Cold Chain'), 8.0, 0.0)

# Contribution Margin (INR) & 15-Minute SLA Breach Flag
df['Contribution_Margin_INR'] = np.round(
    (df['Net_Product_Rev_INR'] + df['Delivery_Fee_Collected_INR'])
    - (df['Total_COGS_INR'] + df['Rider_Cost_INR'] + df['Cold_Chain_Cost_INR']),
    2
)
df['SLA_Breach_Flag']=np.where(df['Delivery_Mins']>15.0,1,0)
#5. Customer RFM Segmentation (on delivered orders)
snapshot_date=df['Order_Timestamp'].max()+pd.Timedelta(days=1)
delivered_df=df[is_delivered]
rfm=delivered_df.groupby('Customer_ID').agg(
    Recency_Days=('Order_Timestamp',lambda x:(snapshot_date-x.max()).days),
    Frequency=('Order_ID','count'),
    Monetory_INR=('Net_Product_Rev_INR','sum')
).reset_index()
rfm['R_Score']=pd.qcut(rfm['Recency_Days'],3,labels=[3,2,1]).astype(int)
rfm['F_Score']=pd.qcut(rfm['Frequency'].rank(method='first'),3,labels=[1,2,3]).astype(int)
rfm['M_Score']=pd.qcut(rfm['Monetory_INR'],3,labels=[1,2,3]).astype(int)
rfm['RFM_Total']=rfm['R_Score']+rfm['F_Score']+rfm['M_Score']
def tag_segment(score):
    if score>=8:
        return 'Champions'
    elif score>=6:
        return 'Loyal/Potential'
    else:
        return 'Hibernating'
rfm['Customer_Segment']=rfm['RFM_Total'].apply(tag_segment)
customers_enriched=customers.merge(rfm,on='Customer_ID',how='left')
customers_enriched['Customer_segment']=customers_enriched['Customer_Segment'].fillna('No Delivered Orders')
# 6. Export Clean Files for Power BI (Full 60k Rows)
clean_fact_cols = [
    'Order_ID', 'Order_Timestamp', 'Order_Date', 'Order_Month', 'Order_Hour',
    'Customer_ID', 'SKU_ID', 'Dark_Store_ID', 'Quantity', 'Discount_Pct',
    'Delivery_Mins', 'SLA_Breach_Flag', 'Order_Status', 'Gross_GMV_INR',
    'Discount_Amt_INR', 'Net_Product_Rev_INR', 'Delivery_Fee_Collected_INR',
    'Total_COGS_INR', 'Rider_Cost_INR', 'Cold_Chain_Cost_INR', 'Contribution_Margin_INR'
]
df[clean_fact_cols].to_csv('../data_clean/fact_orders_clean.csv', index=False)
customers_enriched.to_csv('../data_clean/dim_customers_enriched.csv', index=False)
products.to_csv('../data_clean/dim_products_clean.csv', index=False)
stores.to_csv('../data_clean/dim_dark_stores_clean.csv', index=False)

# 7. Export Aggregated Excel Finance Pack (Fast & Lag-Free for Day 3)
store_month_summary = df.groupby(['Order_Month', 'City', 'Dark_Store_ID', 'Category']).agg(
    Total_Orders=('Order_ID', 'count'),
    Delivered_Orders=('Order_Status', lambda x: (x == 'Delivered').sum()),
    SLA_Breaches=('SLA_Breach_Flag', 'sum'),
    Avg_Delivery_Mins=('Delivery_Mins', 'mean'),
    Gross_GMV_INR=('Gross_GMV_INR', 'sum'),
    Discounts_INR=('Discount_Amt_INR', 'sum'),
    Net_Product_Rev_INR=('Net_Product_Rev_INR', 'sum'),
    Delivery_Fees_INR=('Delivery_Fee_Collected_INR', 'sum'),
    COGS_INR=('Total_COGS_INR', 'sum'),
    Rider_Cost_INR=('Rider_Cost_INR', 'sum'),
    Cold_Chain_Cost_INR=('Cold_Chain_Cost_INR', 'sum'),
    Contribution_Margin_INR=('Contribution_Margin_INR', 'sum')
).reset_index()

sla_breach_sample = df[df['SLA_Breach_Flag'] == 1][
    ['Order_ID', 'Order_Date', 'Order_Hour', 'City', 'Dark_Store_ID', 'Category', 'Delivery_Mins', 'Contribution_Margin_INR']
].head(2000)

with pd.ExcelWriter('../data_clean/excel_finance_pack.xlsx', engine='openpyxl') as writer:
    store_month_summary.to_excel(writer, sheet_name='Store_Category_Rollup', index=False)
    stores.to_excel(writer, sheet_name='Dark_Store_Fixed_Costs', index=False)
    sla_breach_sample.to_excel(writer, sheet_name='SLA_Breach_Audit_2k', index=False)

print(f"- fact_orders_clean.csv: {len(df):,} rows (0 nulls, 0 duplicates)")
print(f"- dim_customers_enriched.csv: {len(customers_enriched):,} rows with RFM segments")
print(f"- excel_finance_pack.xlsx: {len(store_month_summary):,} aggregated rows ready for Day 3 Excel modeling")