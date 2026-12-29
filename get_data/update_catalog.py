import pandas as pd
from pathlib import Path
from datetime import datetime


def main():
    print("Updating catalog")

    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    current_stock_cols = [
        "id",
        "retailer_name",
        "retailer_link",
        "price",
        "image_link",
        "brand",
        "model",
        "cpu",
        "ram",
        "storage",
        "updated_at",
    ]
    price_history_cols = [
        "id",
        "retailer_name",
        "retailer_link",
        "price",
        "updated_at",
    ]
    # Update current stock
    current_stock = pd.DataFrame(columns=current_stock_cols)

    retailer_dir = Path(data_dir / "retailers")

    for csv in retailer_dir.glob("*.csv"):
        retailer_data = pd.read_csv(csv)
        retailer_data = retailer_data[
            [
                "id",
                "retailer_link",
                "image_link",
                "brand",
                "model",
                "cpu",
                "ram",
                "storage",
                "price",
            ]
        ]
        retailer_data["retailer_name"] = csv.stem
        retailer_data["updated_at"] = datetime.now().date()

        retailer_data.dropna(subset=["id", "retailer_name", "updated_at"], inplace=True)
        retailer_data.drop_duplicates(
            subset=["id", "retailer_name", "updated_at"], keep="last", inplace=True
        )
        current_stock = pd.concat([current_stock, retailer_data])

    current_stock.to_csv(data_dir / "current_stock.csv", index=False)

    current_stock_filtered = current_stock.copy()
    current_stock_filtered = current_stock_filtered[price_history_cols]

    # Update price history
    current_stock_filtered.to_csv(
        data_dir / "price_history.csv", mode="a", index=False, header=False
    )


if __name__ == "__main__":
    main()
