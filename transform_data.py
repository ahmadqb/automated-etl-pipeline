import pandas as pd
from sqlalchemy import create_engine

import os
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5433')
engine = create_engine(f'postgresql+psycopg2://admin:password123@{DB_HOST}:{DB_PORT}/ecommerce_db')

# 1. Read the raw tables FROM THE DATABASE 
print("Reading tables from PostgreSQL...")
orders      = pd.read_sql('orders', engine)
items       = pd.read_sql('order_items', engine)
payments    = pd.read_sql('order_payments', engine)
customers   = pd.read_sql('customers', engine)
products    = pd.read_sql('products', engine)
translation = pd.read_sql('category_translation', engine)
reviews     = pd.read_sql('order_reviews', engine)

# 2. Start from order_items (one row per item sold = our grain)
df = items.merge(orders, on='order_id', how='left')

# 3. Attaching customer info
df = df.merge(customers[['customer_id', 'customer_unique_id', 'customer_city', 'customer_state']],
              on='customer_id', how='left')

# 4. Attaching product category, translated to English
products = products.merge(translation, on='product_category_name', how='left')
df = df.merge(products[['product_id', 'product_category_name_english', 'product_weight_g']],
              on='product_id', how='left')
df['product_category_name_english'] = df['product_category_name_english'].fillna('unknown')

# 5. Attaching payment type (some orders paid with 2+ methods -> label 'multiple')
pay = payments.groupby('order_id').agg(
    payment_type=('payment_type', lambda x: x.iloc[0] if x.nunique() == 1 else 'multiple'),
    payment_installments=('payment_installments', 'max'),
).reset_index()
df = df.merge(pay, on='order_id', how='left')

# 6. Attaching review score (one per order)
rev = reviews[['order_id', 'review_score']].drop_duplicates('order_id')
df = df.merge(rev, on='order_id', how='left')

# 7. Business calculations 
purchase  = pd.to_datetime(df['order_purchase_timestamp'], errors='coerce')
delivered = pd.to_datetime(df['order_delivered_customer_date'], errors='coerce')
estimated = pd.to_datetime(df['order_estimated_delivery_date'], errors='coerce')

df['delivery_time_days'] = (delivered - purchase).dt.days
df['delivered_late']     = (delivered > estimated).fillna(False)
approved = pd.to_datetime(df['order_approved_at'], errors='coerce')
carrier  = pd.to_datetime(df['order_delivered_carrier_date'], errors='coerce')
df['approval_time_hours']  = (approved - purchase).dt.total_seconds() / 3600
df['carrier_handoff_days'] = (carrier - approved).dt.days
df['item_total']         = df['price'] + df['freight_value']

# Map Brazilian states -> regions 
regions = {
    'Southeast':    ['SP', 'RJ', 'MG', 'ES'],
    'South':        ['PR', 'SC', 'RS'],
    'Northeast':    ['BA', 'PE', 'CE', 'MA', 'PB', 'RN', 'AL', 'SE', 'PI'],
    'North':        ['AM', 'PA', 'TO', 'RO', 'AC', 'AP', 'RR'],
    'Central-West': ['GO', 'MT', 'MS', 'DF'],
}
state_to_region = {s: r for r, states in regions.items() for s in states}
df['customer_region'] = df['customer_state'].map(state_to_region).fillna('Other')


final_cols = [
    'order_id', 'order_item_id', 'product_id', 'product_category_name_english',
    'customer_id', 'customer_city', 'customer_state', 'customer_region',
    'order_status', 'order_purchase_timestamp',
    'order_delivered_customer_date', 'order_estimated_delivery_date',
    'delivery_time_days', 'delivered_late',
    'price', 'freight_value', 'item_total', 'payment_type', 'review_score', 'customer_unique_id', 'payment_installments', 'product_weight_g', 'approval_time_hours', 'carrier_handoff_days'
]
sales = df[final_cols]
sales.to_sql('sales', engine, if_exists='replace', index=False)


print(f"\nsales table created: {len(sales)} rows")
print(f"Total revenue: R$ {sales['price'].sum():,.2f}")
print(f"Late deliveries: {sales['delivered_late'].mean():.1%} of orders")
print("\nTop 5 categories by revenue:")
print(sales.groupby('product_category_name_english')['price']
      .sum().sort_values(ascending=False).head(5))