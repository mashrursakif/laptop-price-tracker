import pandas as pd
from pathlib import Path

data_dir = Path(__file__).resolve().parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)

current_stock = pd.DataFrame(
    columns=["id", "retailer_name", "retailer_link", "price", "updated_at"]
)

models = pd.DataFrame(
    columns=[
        "id",
        "model",
        "cpu",
        "ram",
        "storage",
        "gpu",
        "gpu_memory",
        "screen_size",
        "resolution",
        "refresh_rate",
        "battery_capacity",
        "image_link",
    ]
)

price_history = pd.DataFrame(
    columns=["id", "retailer_name", "retailer_link", "price", "updated_at"]
)

current_stock.to_csv(data_dir / "current_stock.csv", index=False)
models.to_csv(data_dir / "models.csv", index=False)
price_history.to_csv(data_dir / "price_history.csv", index=False)
