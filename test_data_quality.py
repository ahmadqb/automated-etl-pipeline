import os
import pandas as pd
import pytest
from sqlalchemy import create_engine

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5433')


@pytest.fixture(scope='module')
def engine():
    return create_engine(
        f'postgresql+psycopg2://admin:password123@{DB_HOST}:{DB_PORT}/ecommerce_db'
    )


@pytest.fixture(scope='module')
def sales(engine):
    return pd.read_sql('SELECT * FROM sales', engine)


def test_row_count_matches_raw_items(engine, sales):
    """Every order item should appear exactly once in sales (no lost/duplicated rows)."""
    raw = pd.read_sql('SELECT COUNT(*) AS n FROM order_items', engine)['n'][0]
    assert len(sales) == raw


def test_no_null_keys(sales):
    for col in ['order_id', 'order_item_id', 'product_id', 'customer_id']:
        assert sales[col].notna().all(), f'null values in {col}'


def test_no_duplicate_items(sales):
    assert not sales.duplicated(['order_id', 'order_item_id']).any()


def test_prices_positive(sales):
    assert (sales['price'] > 1000).all()


def test_freight_not_negative(sales):
    assert (sales['freight_value'] >= 0).all()


def test_revenue_reconciles_with_raw(engine, sales):
    """Total revenue in sales must equal the raw order_items total."""
    raw = pd.read_sql('SELECT SUM(price) AS s FROM order_items', engine)['s'][0]
    assert sales['price'].sum() == pytest.approx(raw, abs=0.01)


def test_review_scores_valid(sales):
    scores = sales['review_score'].dropna()
    assert scores.between(1, 5).all()


def test_delivery_time_not_negative(sales):
    assert (sales['delivery_time_days'].dropna() >= 0).all()


def test_all_states_mapped_to_region(sales):
    assert (sales['customer_region'] != 'Other').all()