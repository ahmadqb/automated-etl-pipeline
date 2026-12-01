import pandas as pd
from sqlalchemy import create_engine

import os
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5433')
engine = create_engine(f'postgresql+psycopg2://admin:password123@{DB_HOST}:{DB_PORT}/ecommerce_db')

# CSV file paths and corresponding table names
tables = {
    'dataset/olist_orders_dataset.csv': 'orders',
    'dataset/olist_order_items_dataset.csv': 'order_items',
    'dataset/olist_order_payments_dataset.csv': 'order_payments',
    'dataset/olist_customers_dataset.csv': 'customers',
    'dataset/olist_products_dataset.csv': 'products',
    'dataset/product_category_name_translation.csv': 'category_translation',
    'dataset/olist_order_reviews_dataset.csv': 'order_reviews',
}

for file_path, table_name in tables.items():
    print(f"Loading {file_path} -> {table_name}...")
    df = pd.read_csv(file_path)

   
    if table_name == 'orders':
        date_cols = ['order_purchase_timestamp', 'order_approved_at',
                     'order_delivered_carrier_date', 'order_delivered_customer_date',
                     'order_estimated_delivery_date']
        for col in date_cols:
            df[col] = pd.to_datetime(df[col], errors='coerce')

    df.to_sql(table_name, engine, if_exists='replace', index=False)
    print(f"  Done: {len(df)} rows")

print("All 7 tables loaded into PostgreSQL!")
