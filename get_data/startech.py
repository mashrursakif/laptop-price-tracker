import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
from pathlib import Path
from laptop_price_tracker.helpers import *

data_dir = Path(__file__).resolve().parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)

# Gather page links for all laptops

item_page_links = []

limit = 90
page_count = 1
while True:
    laptop_list_url = f"https://www.startech.com.bd/laptop-notebook?filter_status=7&page={page_count}&limit={limit}"

    try:
        list_res = requests.get(laptop_list_url)
        list_soup = BeautifulSoup(list_res.text, "html.parser")

        print(f"Gathering page: {page_count}")

        items = list_soup.select(".p-item-img")
        if len(items) > 0:
            for item in items:
                a_tag = item.select_one("a")

                if a_tag and a_tag.has_attr("href"):
                    href = a_tag["href"]
                    item_page_links.append(href)

            page_count += 1
        else:
            print(f"Page {page_count} is empty. Breaking loop")
            break
    except Exception as e:
        print("Error gathering laptop list", e)


startech_properties_map = {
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


def cleanup_data(item_data, item_link):
    clean_item_data = {}

    # Model
    clean_item_data["model"] = cleanup_model_name(item_data["Model"])

    # Retail Info
    clean_item_data["retailer_link"] = item_link

    clean_item_data["price"] = re.sub(r"\D", "", item_data["Price"]) + "tk"

    # CPU
    if "Processor Brand" in item_data:
        item_data["Processor"] = (
            item_data["Processor Brand"] + " " + item_data["Processor Model"]
        )
    else:
        item_data["Processor"] = item_data["Processor Model"]

    # Clean up properties
    for k in startech_properties_map.keys():
        if startech_properties_map[k] in item_data:
            clean_item_data[k] = cleanup_functions_map[k](
                item_data[startech_properties_map[k]]
            )
        else:
            clean_item_data[k] = "unknown"

    # Create hash ID
    clean_item_data["id"] = create_hash(clean_item_data)

    return clean_item_data


current_models = pd.read_csv(data_dir / "models.csv")
current_ids = set(current_models["id"].dropna())

# Gather data for all laptop
item_data_list = []

for idx, item_link in enumerate(item_page_links):
    item_data = {}

    try:
        print(f"Gathering data for item {idx + 1} of {len(item_page_links)}")
        item_res = requests.get(item_link)
        item_soup = BeautifulSoup(item_res.text, "html.parser")

        price_new_tag = item_soup.select_one(".price-new")
        if price_new_tag and price_new_tag.text:
            item_data["Price"] = price_new_tag.text
        else:
            price_tag = item_soup.select_one(".price")
            if price_tag and price_tag.text:
                item_data["Price"] = price_tag.text
            else:
                item_data["Price"] = "unknown"

        desc_container = item_soup.select_one(".short-description")
        if desc_container:
            for li in desc_container.select("li"):
                if "Model:" in li.text:
                    item_data["Model"] = extract_model_from_text(li.text[6:].strip())
                    break
                else:
                    item_data["Model"] = "unknown"

        for tr in item_soup.select("tr"):
            td_name = tr.select_one(".name")
            if td_name:
                name = td_name.text
                value = tr.select_one(".value").text
                item_data[name] = value

        clean_item_data = cleanup_data(item_data, item_link)
        item_data_list.append(clean_item_data)

        if clean_item_data["id"] not in current_ids:
            model_data = {
                k: v for k, v in clean_item_data.items() if k in current_models.columns
            }
            current_models.loc[len(current_models)] = model_data

    except Exception as e:
        print("Error gathering item data", e)

current_models.to_csv(data_dir / "models.csv", index=False)

# Save Data
data_df = pd.DataFrame(item_data_list)
data_df = data_df.replace(r"^\s*$", np.nan, regex=True).fillna("unknown")

data_df.to_csv(data_dir / "retailers/startech.csv", index=False)
