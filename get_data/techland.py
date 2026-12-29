import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
from pathlib import Path

from laptop_price_tracker.helpers import *


def main():
    print("gathering Techland data")

    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    item_page_links = []

    limit = 100
    page_count = 1

    while True:
        with requests.Session() as session:
            completed = False

            site_url = "https://www.techlandbd.com/"
            laptop_list_url = f"https://www.techlandbd.com/shop-laptop-computer/brand-laptops?page={page_count}"
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": site_url,
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-User": "?1",
            }

            # Get page links
            try:
                session.headers.update(headers)
                session.get(site_url, timeout=15)

                list_res = session.get(laptop_list_url, timeout=15)
                list_soup = BeautifulSoup(list_res.text, "html.parser")

                print(f"Gathering page: {page_count}")

                items = list_soup.select("#product-container > div")
                if len(items) > 0:
                    for item in items:
                        status_tag = item.find(
                            "span", string=["Up Coming", "Pre-Order", "Out of Stock"]
                        )
                        if status_tag is not None:
                            completed = True
                            break

                        a_tag = item.select_one("a")

                        if a_tag and a_tag.has_attr("href"):
                            href = a_tag["href"]
                            item_page_links.append(href)

                    if completed:
                        print(
                            f"Gathered all in-stock items (page {page_count}). Breaking loop"
                        )
                        break

                    page_count += 1
                else:
                    print(f"Page {page_count} is empty. Breaking loop")
                    break
            except Exception as e:
                print("Error gathering laptop list", e)

    techland_properties_map = {
        "cpu": "Processor",
        "ram": "Memory Size",
        "storage": "Storage",
        "gpu": "GPU Chipset",
        "gpu_memory": "GPU Memory Size",
        "screen_size": "Screen Size",
        "resolution": "Resolution",
        "refresh_rate": "Refresh Rate",
        "battery_capacity": "Battery capacity",
    }

    current_models = pd.read_csv(data_dir / "models.csv")
    current_ids = set(current_models["id"].dropna())

    item_data_list = []

    with requests.Session() as session:
        for idx, item_link in enumerate(item_page_links):
            item_data = {}

            try:
                print(f"Gathering data for item {idx + 1} of {len(item_page_links)}")
                session.headers.update(headers)
                session.get(site_url, timeout=15)

                item_data = {}

                item_res = session.get(item_link)
                item_soup = BeautifulSoup(item_res.text, "html.parser")

                price_tag = item_soup.select_one(".pdp-price-value")
                if price_tag and price_tag.text:
                    item_data["Price"] = price_tag.text
                else:
                    item_data["Price"] = "unknown"

                image_tag = item_soup.select_one("#main-image")
                item_data["image_link"] = image_tag.get("src")

                brand_pattern = re.compile(r"brand", flags=re.IGNORECASE)
                model_pattern = re.compile(r"model", flags=re.IGNORECASE)
                brand_tag = None
                model_tag = None
                for span in item_soup.select(".pdp-meta-chip span"):
                    if span.get_text(strip=True) and model_pattern.search(
                        span.get_text()
                    ):
                        model_tag = span.find_next_sibling()

                    if span.get_text(strip=True) and brand_pattern.search(
                        span.get_text()
                    ):
                        brand_tag = span.find_next_sibling()

                if brand_tag:
                    item_data["Brand"] = brand_tag.text.strip().lower()
                else:
                    item_data["Brand"] = "unknown"

                if model_tag:
                    item_data["Model"] = extract_model_from_text(model_tag.text.strip())
                else:
                    item_data["Model"] = "unknown"

                spec_labels = item_soup.select(".pdp-spec-label")
                spec_values = item_soup.select(".pdp-spec-value")

                for idx, _ in enumerate(spec_labels):
                    item_data[spec_labels[idx].text] = spec_values[idx].text

                clean_item_data = cleanup_data(
                    item_data, item_link, techland_properties_map
                )
                item_data_list.append(clean_item_data)

                if clean_item_data["id"] not in current_ids:
                    model_data = {
                        k: v
                        for k, v in clean_item_data.items()
                        if k in current_models.columns
                    }
                    current_models.loc[len(current_models)] = model_data

            except Exception as e:
                print("Error gathering laptop list", e)

    current_models.to_csv(data_dir / "models.csv", index=False)

    data_df = pd.DataFrame(item_data_list)
    data_df = data_df.replace(r"^\s*$", np.nan, regex=True).fillna("unknown")

    data_df.to_csv(data_dir / "retailers/techland.csv", index=False)

    print("Finished gathering Techland data")


if __name__ == "__main__":
    main()
