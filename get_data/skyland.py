import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
import requests
from bs4 import BeautifulSoup
import re

from pathlib import Path

from laptop_price_tracker.helpers import *


def main():
    print("gathering Skyland data")

    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Get page links
    item_page_links = []

    limit = 90
    page_count = 1
    while True:
        laptop_list_url = f"https://www.skyland.com.bd/laptop-notebook/all-laptop?stock_status=9&limit={limit}&page={page_count}"

        try:
            list_res = requests.get(laptop_list_url)
            list_soup = BeautifulSoup(list_res.text, "html.parser")

            print(f"Gathering page: {page_count}")

            items = list_soup.select("#product-grid div.image a")
            if len(items) > 0:
                for item in items:
                    if item and item.has_attr("href"):
                        href = item["href"]
                        item_page_links.append(href)

                page_count += 1
            else:
                print(f"Page {page_count} is empty. Breaking loop")
                break
        except Exception as e:
            print("Error gathering laptop list", e)

    skyland_properties_map = {
        "cpu": "Processor",
        "ram": "RAM",
        "storage": "Storage Capacity",
        "gpu": "Graphics Model",
        "gpu_memory": "Graphics Memory",
        "screen_size": "Display Size",
        "resolution": "Display Resolution",
        "refresh_rate": "Refresh Rate",
        "battery_capacity": "Battery Capacity",
    }

    current_models = pd.read_csv(data_dir / "models.csv")
    current_ids = set(current_models["id"].dropna())

    # Get all laptop data
    item_data_list = []

    for idx, item_link in enumerate(item_page_links):
        item_data = {}

        try:
            print(f"Gathering data for item {idx + 1} of {len(item_page_links)}")
            item_res = requests.get(item_link)
            item_soup = BeautifulSoup(item_res.text, "html.parser")

            price_tag = item_soup.select_one("#product .payment-card__amount")
            if price_tag and price_tag.text:
                item_data["Price"] = price_tag.text
            else:
                item_data["Price"] = "unknown"

            image_tag = item_soup.select_one("#main-image")
            item_data["image_link"] = image_tag.get("src")

            item_data["Brand"] = "unknown"
            brand_label = item_soup.find(
                "span", string=re.compile(r"^\s*brand\s*:\s*$", flags=re.IGNORECASE)
            )
            if brand_label:
                brand_tag = brand_label.find_next_sibling()
                if brand_tag:
                    item_data["Brand"] = brand_tag.text.strip().lower()

            item_data["Model"] = "unknown"
            model_label = item_soup.find(
                "span", string=re.compile(r"^\s*model\s*:\s*$", flags=re.IGNORECASE)
            )
            if model_label:
                model_tag = model_label.find_next_sibling()
                if model_tag:
                    item_data["Model"] = extract_model_from_text(
                        model_tag.text.strip()
                    ).lower()

            for tr in item_soup.select("tr"):
                tds = tr.select("td")
                if len(tds) == 2:
                    k = tds[0].getText(strip=True)
                    v = tds[1].getText(strip=True)

                    item_data[k] = v

            clean_item_data = cleanup_data(item_data, item_link, skyland_properties_map)
            item_data_list.append(clean_item_data)

            if clean_item_data["id"] not in current_ids:
                model_data = {
                    k: v
                    for k, v in clean_item_data.items()
                    if k in current_models.columns
                }
                current_models.loc[len(current_models)] = model_data

        except Exception as e:
            print("Error gathering item data", e)

    current_models.to_csv(data_dir / "models.csv", index=False)

    data_df = pd.DataFrame(item_data_list)
    data_df = data_df.replace(r"^\s*$", np.nan, regex=True).fillna("unknown")

    data_df.to_csv(data_dir / "retailers/skyland.csv", index=False)

    print("Finished gathering Skyland data")


if __name__ == "__main__":
    main()
