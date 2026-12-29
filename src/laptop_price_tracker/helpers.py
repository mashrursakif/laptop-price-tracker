import re
import hashlib


def check_product_code(word):
    word = word.lower()

    len_cond = len(word) > 3 and len(word) < 20
    num_letter_cond = bool(re.search(r"^(?=.*[a-zA-Z])(?=.*\d)", word))
    all_num_cond = bool(re.fullmatch(r"\d+", word))

    # all_letters = re.sub(r"[^a-zA-Z]", "", word)
    # all_vowels = re.findall(r"[aeiou]", all_letters)
    # vowel_ratio = len(all_vowels) / len(all_letters)
    # vowel_cond = vowel_ratio < 0.4

    if len_cond and (num_letter_cond or all_num_cond):
        return True
    else:
        return False


def extract_model_from_text(text):
    model_name = ""
    for word in text.split(" "):
        if check_product_code(word):
            break
        else:
            model_name += f"{word} "

    model_name = model_name.strip()

    # Edge case where the model name consists of nothing but jargon (e.g: HP 15-fc0628AU) return the original name
    if model_name == "":
        return text

    return model_name.lower()


def create_hash(item_data):
    hashed_cols = [
        "model",
        "cpu",
        "ram",
        "gpu",
        "storage",
        "screen_size",
    ]

    raw_id = ""
    for idx, col in enumerate(hashed_cols):
        if idx != 0:
            raw_id += "|"
        raw_id += item_data[col].lower().strip()

    return hashlib.sha256(raw_id.encode("utf-8")).hexdigest()


# Cleanup functions


def cleanup_data(item_data, item_link, properties_map):
    clean_item_data = {}

    # Brand and Model
    clean_item_data["model"] = cleanup_model_name(item_data["Model"])
    clean_item_data["brand"] = item_data["Brand"]

    # Retail Info
    clean_item_data["retailer_link"] = item_link

    clean_item_data["price"] = re.sub(r"\D", "", item_data["Price"]) + "tk"

    clean_item_data["image_link"] = item_data["image_link"]

    if "Processor Brand" in item_data and (
        item_data["Processor Brand"] not in item_data["Processor Model"]
    ):
        item_data["Processor"] = (
            item_data["Processor Brand"] + " " + item_data["Processor Model"]
        )
    else:
        item_data["Processor"] = item_data["Processor Model"]

    # Clean up properties
    for k in properties_map.keys():
        if properties_map[k] in item_data:
            clean_item_data[k] = cleanup_functions_map[k](item_data[properties_map[k]])
        else:
            clean_item_data[k] = "unknown"

    # Create hash ID
    clean_item_data["id"] = create_hash(clean_item_data)

    return clean_item_data


def cleanup_model_name(text):
    remove_model_words = [
        "gaming",
        "laptop",
        "workstation",
        "touch",
        "touchscreen",
        "oled",
    ]
    model_name = ""
    for word in text.split(" "):
        if word.lower() not in remove_model_words:
            model_name += f"{word} "

    return extract_model_from_text(model_name.strip())


def cleanup_cpu(text):
    remove_cpu_words = [
        "processor",
        "cpu",
    ]
    clean_cpu_text = ""
    for word in re.split(r"[\\/; \s]+", text):
        if word.lower() not in remove_cpu_words:
            clean_cpu_text += f"{word} "

    cpu_name = re.split(r"[(,.]", clean_cpu_text)[0].strip()

    return re.sub(r"[®™]", "", cpu_name)


def parse_memory(text):
    memory_stripped = re.sub(r"\(.*?\)", "", text).strip().lower()
    end_idx = -1
    for unit in ["mb", "gb", "tb"]:
        end_idx = memory_stripped.find(unit)
        if end_idx > -1:
            break

    start_idx = end_idx
    # Ignore space before unit
    if memory_stripped[end_idx - 1] == " ":
        start_idx -= 1

    while start_idx >= 0:
        # Wait til next empty space
        if memory_stripped[start_idx - 1] == " " or start_idx == 0:
            break
        start_idx -= 1

    if start_idx > -1 and end_idx > -1:
        memory_stripped = memory_stripped[start_idx:end_idx]

    memory_amount = re.sub(r"\D", "", memory_stripped)

    for sym in ["*", "x", "+"]:
        sym_idx = memory_stripped.find(sym)
        if sym_idx == -1:
            continue

        num1 = int(re.sub(r"\D", "", memory_stripped[:sym_idx]))
        num2 = int(re.sub(r"\D", "", memory_stripped[sym_idx + 1 :]))

        if sym == "*" or sym == "x":
            memory_amount = num1 * num2
        elif sym == "+":
            memory_amount = num1 + num2
        else:
            memory_amount = num1

    return memory_amount


def cleanup_ram(text):
    return str(parse_memory(text)) + "GB"


def cleanup_storage(text):
    storage = str(parse_memory(text))
    # storage = re.sub(r"[^0-9.]", "", text)
    if "tb" in text.lower():
        return storage + "TB"
    elif "mb" in text.lower():
        return storage + "MB"

    return storage + "GB"


def cleanup_gpu(text):
    remove_gpu_words = [
        "graphics",
        "gpu",
        "geforce",
        "nvidia",
        "amd",
        "intel",
    ]
    clean_gpu_text = ""
    for word in re.split(r"[\\/; \s]+", text):
        if word.lower() not in remove_gpu_words:
            clean_gpu_text += f"{word} "

    gpu_keywords = [
        "rtx",
        "gtx",
        "radeon",
        "arc",
        "integrated",
        "igpu",
    ]
    kw_found = False

    gpu_name = ""
    clean_gpu_text_list = clean_gpu_text.split(" ")
    for idx, w in enumerate(clean_gpu_text_list):
        if w.lower() in gpu_keywords:
            gpu_name += f"{w} "
            if (idx + 1) < len(clean_gpu_text_list):
                gpu_name += clean_gpu_text_list[idx + 1]

            kw_found = True
            break

    if not kw_found:
        gpu_name = clean_gpu_text

    return re.sub(r"[®™]", "", gpu_name.strip())


def cleanup_gpu_memory(text):
    gpu_memory_amount = re.sub(r"\D", "", text)
    if gpu_memory_amount == "":
        return "unknown"
    else:
        return gpu_memory_amount + "GB"


def cleanup_screen_size(text):
    return re.sub(r"[^0-9.]", "", text) + "inch"


def cleanup_resolution(text):
    resolution_map = {
        "2k": "QHD",
        "2.5k": "QHD",
        "2.8k": "QHD",
        "3k": "QHD",
        "3.2k": "QHD",
        "wqxga": "QHD",
        "4k": "UHD",
    }

    resolution_text = re.sub(r"[^0-9a-zA-Z.\s]", " ", text)

    res_arr = re.split(r"[\\/; ()x\s]+", resolution_text)

    found_match = False
    for w in res_arr:
        w = w.lower()
        if w in resolution_map:
            found_match = True
            resolution_text = resolution_map[w]
            break

    if not found_match:
        numerics = [int(n) for n in res_arr if n.isdigit()]
        if len(numerics) == 0:
            resolution_text = "unknown"
        else:
            resolution_text = map_resolution_range(max(numerics))

    return resolution_text


def map_resolution_range(n):
    if n > 3800:
        return "UHD"
    if n > 2500:
        return "QHD"
    if n > 1000:
        return "FHD"
    return "HD"


def cleanup_refresh_rate(text):
    match = re.search(r"^[0-9]+", text)
    if not match:
        return "unknown"
    else:
        return f"{match.group(0)}hz"


def cleanup_battery(text):
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*wh+", text, flags=re.IGNORECASE)
    if not match:
        return "unknown"
    else:
        return f"{match.group(1)}wh"


cleanup_functions_map = {
    "cpu": cleanup_cpu,
    "ram": cleanup_ram,
    "storage": cleanup_storage,
    "gpu": cleanup_gpu,
    "gpu_memory": cleanup_gpu_memory,
    "screen_size": cleanup_screen_size,
    "resolution": cleanup_resolution,
    "refresh_rate": cleanup_refresh_rate,
    "battery_capacity": cleanup_battery,
}
