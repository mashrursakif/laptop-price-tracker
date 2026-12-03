import pandas as pd
from pathlib import Path
from datetime import datetime

data_dir = Path(__file__).resolve().parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)

# current_stock = pd.read_csv(data_dir / "current_stock.csv")
price_history = pd.read_csv(data_dir / "price_history.csv")

current_stock = pd.DataFrame(
    columns=["id", "retailer_link", "retailer_name", "current_price", "updated_at"]
)

retailer_dir = Path(data_dir / "retailers")

for csv in retailer_dir.glob("*.csv"):
    retailer_data = pd.read_csv(csv)
    retailer_data = retailer_data[["id", "retailer_link", "price"]]
    retailer_data.rename(columns={"price": "current_price"}, inplace=True)
    retailer_data["retailer_name"] = csv.stem
    retailer_data["updated_at"] = datetime.now().date()

    current_stock = pd.concat([current_stock, retailer_data])

current_stock.to_csv(data_dir / "current_stock.csv", index=False)
