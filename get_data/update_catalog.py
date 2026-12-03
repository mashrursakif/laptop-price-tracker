import pandas as pd
from pathlib import Path
from datetime import datetime

data_dir = Path(__file__).resolve().parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)

# Update current stock

current_stock = pd.DataFrame(
    columns=["id", "retailer_name", "retailer_link", "price", "updated_at"]
)

retailer_dir = Path(data_dir / "retailers")

for csv in retailer_dir.glob("*.csv"):
    retailer_data = pd.read_csv(csv)
    retailer_data = retailer_data[["id", "retailer_link", "price"]]
    retailer_data["retailer_name"] = csv.stem
    retailer_data["updated_at"] = datetime.now().date()

    retailer_data.dropna(subset=["id", "retailer_name", "updated_at"], inplace=True)
    retailer_data.drop_duplicates(
        subset=["id", "retailer_name", "updated_at"], keep="last", inplace=True
    )
    current_stock = pd.concat([current_stock, retailer_data])

current_stock.to_csv(data_dir / "current_stock.csv", index=False)

# Update price history
current_stock.to_csv(
    data_dir / "price_history.csv", mode="a", index=False, header=False
)
