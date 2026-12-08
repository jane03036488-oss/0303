from pathlib import Path
import zipfile
import pandas as pd


def load_dataset(csv_name: str = "Grocery_Inventory_and_Sales_Dataset.csv") -> pd.DataFrame:
    project_dir = Path(__file__).resolve().parent
    search_dirs = [
        project_dir,
        Path.cwd(),
        Path.home() / "Downloads",
    ]

    for base_dir in search_dirs:
        zip_file = base_dir / "archive.zip"
        csv_file = base_dir / csv_name

        if zip_file.exists():
            with zipfile.ZipFile(zip_file, "r") as zf:
                with zf.open(csv_name) as f:
                    print(f"讀取來源: {zip_file} -> {csv_name}")
                    return pd.read_csv(f)

        if csv_file.exists():
            print(f"讀取來源: {csv_file}")
            return pd.read_csv(csv_file)

    raise FileNotFoundError(
        f"找不到 archive.zip 或 {csv_name}，請將檔案放到 {project_dir} 或 Downloads 資料夾。"
    )


def analyze_inventory_and_sales(df: pd.DataFrame) -> pd.DataFrame:
    cleaned_price = (
        df["Unit_Price"]
        .astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    df = df.copy()
    df["Unit_Price_Num"] = pd.to_numeric(cleaned_price, errors="coerce")
    df["Stock_Quantity"] = pd.to_numeric(df["Stock_Quantity"], errors="coerce")
    df["Sales_Volume"] = pd.to_numeric(df["Sales_Volume"], errors="coerce")

    invalid_rows = df["Unit_Price_Num"].isna().sum()
    if invalid_rows > 0:
        print(f"警告：有 {invalid_rows} 筆 Unit_Price 無法轉為數值，已略過計算。")
        df = df.dropna(subset=["Unit_Price_Num", "Stock_Quantity", "Sales_Volume"])

    df["Stock_Value"] = df["Stock_Quantity"] * df["Unit_Price_Num"]
    df["Revenue"] = df["Sales_Volume"] * df["Unit_Price_Num"]
    df["Revenue_90pct"] = df["Revenue"] * 0.9

    summary = (
        df.groupby("Product_Name", as_index=False)
        .agg(
            Total_Stock_Qty=("Stock_Quantity", "sum"),
            Total_Stock_Value=("Stock_Value", "sum"),
            Total_Sales_Volume=("Sales_Volume", "sum"),
            Original_Revenue=("Revenue", "sum"),
            Discounted_90pct_Revenue=("Revenue_90pct", "sum"),
        )
        .sort_values("Total_Sales_Volume", ascending=False)
        .reset_index(drop=True)
    )

    for col in ["Total_Stock_Value", "Original_Revenue", "Discounted_90pct_Revenue"]:
        summary[col] = summary[col].round(2)

    top_by_volume = summary.iloc[0]
    top_by_revenue = summary.sort_values("Discounted_90pct_Revenue", ascending=False).iloc[0]

    print(f"最暢銷商品（依累計銷量）: {top_by_volume['Product_Name']} ({top_by_volume['Total_Sales_Volume']})")
    print(
        f"最高營收商品（9 折後）: {top_by_revenue['Product_Name']} "
        f"(${top_by_revenue['Discounted_90pct_Revenue']:,.2f})"
    )
    print(f"全表總庫存價值: ${df['Stock_Value'].sum():,.2f}")
    print(f"全表 9 折後總收入: ${df['Revenue_90pct'].sum():,.2f}")
    print("\n--- 累計銷量前 15 名 ---")
    print(summary.head(15).to_string(index=False))

    output_path = Path(__file__).resolve().parent / "product_summary.csv"
    summary.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n已匯出完整彙總表至: {output_path}")

    return summary


if __name__ == "__main__":
    raw_df = load_dataset()
    analyze_inventory_and_sales(raw_df)