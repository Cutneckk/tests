import pandas
import logging
import re
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def parse_price(price_str):
    if not price_str or pandas.isna(price_str):
        return 0.0
    digits = re.sub(r'[^\d]', '', str(price_str))
    return float(digits) if digits else 0.0


def parse_rating(rating_str):
    if not rating_str or pandas.isna(rating_str):
        return 0.0
    try:
        return float(str(rating_str).replace(',', '.'))
    except (ValueError, TypeError):
        return 0.0


def filter_products(input_file, output_file=None, min_rating=4.5, max_price=10000):
    if not Path(input_file).exists():
        logging.error(f"File not found: {input_file}")
        return pandas.DataFrame()

    logging.info(f"Reading file: {input_file}")

    try:
        df = pandas.read_excel(input_file)
        logging.info(f"Loaded {len(df)} products")
    except Exception as e:
        logging.error(f"Error reading file: {e}")
        return pandas.DataFrame()

    df["_price_num"] = df["Цена"].apply(parse_price)
    df["_rating_num"] = df["Рейтинг"].apply(parse_rating)

    before_price = len(df)
    df = df[df["_price_num"] <= max_price]
    logging.info(f"Price <= {max_price}: {before_price} -> {len(df)} products")

    before_rating = len(df)
    df = df[df["_rating_num"] >= min_rating]
    logging.info(f"Rating >= {min_rating}: {before_rating} -> {len(df)} products")

    df = df.drop(columns=["_price_num", "_rating_num"], errors="ignore")

    if output_file and len(df) > 0:
        df.to_excel(output_file, index=False)
        logging.info(f"Saved {len(df)} products to {output_file}")

    return df


if __name__ == "__main__":
    result = filter_products(
        input_file="wb.xlsx",
        output_file="filtered.xlsx",
        min_rating=4.5,
        max_price=10000
    )

    if not result.empty:
        logging.info(f"Found {len(result)} products matching criteria")
    else:
        logging.warning("No products match the criteria")