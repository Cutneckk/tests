import requests
import pandas
import logging
import time
import random
from typing import List, Dict

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def make_request(url: str, params: dict = None, headers: dict = None, max_retries: int = 3) -> requests.Response:
    for attempt in range(max_retries):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=15)
            if response.status_code == 429:
                wait_time = (attempt + 1) * 2 + random.uniform(0, 1)
                logging.warning(f"Rate limited (429), waiting {wait_time:.1f}s")
                time.sleep(wait_time)
                continue
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise
            wait_time = (attempt + 1) + random.uniform(0, 1)
            logging.warning(f"Request failed: {e}, retrying")
            time.sleep(wait_time)
    raise Exception("Max retries exceeded")


def get_products_from_api(search_query: str, limit: int = 10) -> List[Dict]:
    result = []
    search_url = "https://search.wb.ru/exactmatch/ru/common/v4/search"

    params = {
        "appType": 1,
        "curr": "rub",
        "dest": -1257786,
        "query": search_query,
        "resultset": "catalog",
        "sort": "popular",
        "spp": 30,
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        response = make_request(search_url, params=params, headers=headers)
        data = response.json()
        products = data.get('data', {}).get('products', []) or data.get('products', [])

        for idx, product in enumerate(products[:limit]):
            try:
                nm_id = product.get('id', '')
                if not nm_id:
                    continue

                price = extract_price_from_sizes(product)
                sizes_list = extract_sizes(product)
                sizes_str = ", ".join(sizes_list)
                stock = product.get('totalQuantity', 0) or 0

                seller_name = product.get('supplier', '') or product.get('brand', '')
                supplier_id = product.get('supplierId', '')
                seller_link = f"https://www.wildberries.ru/seller/{supplier_id}" if supplier_id else ""

                vol = f"vol{str(nm_id)[:1]}"
                part = f"part{str(nm_id)[:4]}"
                images = [f"https://basket-{vol}.wb.ru/v1/{part}/{nm_id}/big/1.webp"]

                product_info = {
                    "ID": str(nm_id),
                    "Артикул": str(nm_id),
                    "Ссылка": f"https://www.wildberries.ru/catalog/{nm_id}/detail.aspx",
                    "Бренд": product.get('brand', ''),
                    "Название": product.get('name', ''),
                    "Цена": price,
                    "Рейтинг": str(product.get('reviewRating', 0)),
                    "Отзывы": str(product.get('feedbacks', 0)),
                    "Изображения": ", ".join(images[:3]),
                    "Продавец": seller_name,
                    "Ссылка_на_продавца": seller_link,
                    "Размеры": sizes_str,
                    "Остатки": stock,
                }

                result.append(product_info)
                time.sleep(random.uniform(0.5, 1.5))

            except Exception as e:
                logging.error(e)
                continue

    except Exception as e:
        logging.error(e)

    return result


def extract_price_from_sizes(product: Dict) -> str:
    try:
        sizes = product.get('sizes', [])
        if sizes and isinstance(sizes, list):
            first_size = sizes[0]
            price_obj = first_size.get('price', {})
            if isinstance(price_obj, dict):
                price_value = price_obj.get('product') or price_obj.get('basic', 0)
                if price_value:
                    price_rub = int(price_value) // 100
                    return f"{price_rub} ₽"
    except Exception as e:
        logging.debug(e)
    return "0 ₽"


def extract_sizes(product: Dict) -> List[str]:
    sizes = []
    try:
        sizes_data = product.get('sizes', [])
        if sizes_data and isinstance(sizes_data, list):
            for size in sizes_data:
                if isinstance(size, dict):
                    size_name = size.get('name', '')
                    if size_name:
                        sizes.append(size_name)
    except Exception as e:
        logging.debug(e)
    return sizes


def save_products(products: List[Dict], filename: str = "wb.xlsx"):
    if not products:
        logging.error("No Data")
        return False
    df = pandas.DataFrame(products)
    df.to_excel(filename, index=False)
    return True


def main(search_query: str, max_items: int = 10):
    logging.info(search_query)

    products = get_products_from_api(search_query, limit=max_items)

    if products:
        save_products(products)
        logging.info("Successfully saved products")
    else:
        logging.error("Nothing found")


if __name__ == "__main__":
    main("пальто из натуральной кожи", max_items=20)