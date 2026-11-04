"""
ml/data_processing.py
---------------------
Phase 3: Data Processing Module

This module is responsible for:
1. Loading all season CSV files (2020/21 through 2024/25) from the dataset/ directory.
2. Filtering out unnecessary columns (e.g., bookmaker odds) and keeping only essential match stats.
3. Converting the 'Date' column to standard datetime objects.
4. Sorting matches chronologically from oldest to newest.
5. Cleaning missing, incomplete, or invalid match records.
6. Exporting the cleaned, unified dataset to 'dataset/cleaned_matches.csv'.
"""

import os
import glob
import pandas as pd


# Essential columns required for analysis and feature engineering
COLUMNS_TO_KEEP = [
    "Date",
    "HomeTeam",
    "AwayTeam",
    "FTHG",  # Full Time Home Goals
    "FTAG",  # Full Time Away Goals
    "FTR",   # Full Time Result (H: Home Win, D: Draw, A: Away Win) - TARGET
    "HS",    # Home Shots
    "AS",    # Away Shots
    "HST",   # Home Shots on Target
    "AST",   # Away Shots on Target
    "HC",    # Home Corners
    "AC",    # Away Corners
    "HF",    # Home Fouls
    "AF"     # Away Fouls
]


def load_raw_datasets(dataset_dir):
    """
    Finds and reads all La Liga season files matching 'SP1_*.csv'.
    Attaches a 'Season' column to track the season origin.
    """
    pattern = os.path.join(dataset_dir, "SP1_*.csv")
    csv_files = sorted(glob.glob(pattern))

    if not csv_files:
        raise FileNotFoundError(f"No CSV files found matching '{pattern}'")

    dataframes = []
    for filepath in csv_files:
        filename = os.path.basename(filepath)
        # Extract season label from filename, e.g., 'SP1_2021.csv' -> '2020-21'
        season_code = filename.replace("SP1_", "").replace(".csv", "")
        if len(season_code) == 4:
            season_label = f"20{season_code[:2]}-20{season_code[2:]}"
        else:
            season_label = season_code

        df = pd.read_csv(filepath)
        df["Season"] = season_label
        dataframes.append(df)
        print(f"[INFO] Loaded {filename} ({len(df)} rows) - Season: {season_label}")

    # Combine all season DataFrames into one
    combined_df = pd.concat(dataframes, ignore_index=True)
    return combined_df


def clean_match_data(df):
    """
    Performs data cleaning:
    - Filters only required columns
    - Parses dates in standard format (day-first)
    - Sorts records chronologically
    - Drops any rows with missing essential values
    - Strips whitespace from team names
    """
    cols = ["Season"] + COLUMNS_TO_KEEP
    # Keep only columns that exist
    available_cols = [c for c in cols if c in df.columns]
    cleaned = df[available_cols].copy()

    # 1. Strip whitespace from team names and result
    cleaned["HomeTeam"] = cleaned["HomeTeam"].astype(str).str.strip()
    cleaned["AwayTeam"] = cleaned["AwayTeam"].astype(str).str.strip()
    cleaned["FTR"] = cleaned["FTR"].astype(str).str.strip().str.upper()

    # 2. Parse Date column into datetime (European football data uses DD/MM/YYYY)
    cleaned["Date"] = pd.to_datetime(cleaned["Date"], dayfirst=True, errors="coerce")

    # 3. Drop rows where critical fields are null (Date, Teams, or Result)
    initial_count = len(cleaned)
    cleaned = cleaned.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTR"])
    dropped_count = initial_count - len(cleaned)
    if dropped_count > 0:
        print(f"[INFO] Dropped {dropped_count} rows with missing essential fields.")

    # 4. Filter out any unexpected result labels (valid outcomes are only 'H', 'D', 'A')
    valid_results = ["H", "D", "A"]
    cleaned = cleaned[cleaned["FTR"].isin(valid_results)]

    # 5. Ensure numeric stat columns are non-negative integers
    numeric_cols = ["FTHG", "FTAG", "HS", "AS", "HST", "AST", "HC", "AC", "HF", "AF"]
    for col in numeric_cols:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce").fillna(0).astype(int)

    # 6. Sort chronologically from oldest match to newest
    cleaned = cleaned.sort_values(by=["Date"]).reset_index(drop=True)

    return cleaned


def process_and_save():
    """
    Orchestrates loading, cleaning, and exporting the dataset.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    dataset_dir = os.path.join(base_dir, "..", "dataset")
    output_path = os.path.join(dataset_dir, "cleaned_matches.csv")

    print("=" * 60)
    print("PHASE 3: DATA PROCESSING MODULE EXECUTION")
    print("=" * 60)

    # 1. Load raw data
    raw_df = load_raw_datasets(dataset_dir)
    print(f"\n[INFO] Total raw rows loaded: {len(raw_df)}")

    # 2. Clean data
    cleaned_df = clean_match_data(raw_df)
    print(f"[INFO] Total cleaned matches: {len(cleaned_df)}")
    print(f"[INFO] Date range: {cleaned_df['Date'].min().strftime('%Y-%m-%d')} to {cleaned_df['Date'].max().strftime('%Y-%m-%d')}")
    print(f"[INFO] Total unique teams: {cleaned_df['HomeTeam'].nunique()}")

    # 3. Save cleaned dataset
    cleaned_df.to_csv(output_path, index=False)
    print(f"\n[SUCCESS] Cleaned dataset saved to: {output_path}")
    print("=" * 60)

    # Preview sample
    print("\nSample of Cleaned Data (first 5 matches):")
    preview_cols = ["Date", "Season", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HST", "AST"]
    print(cleaned_df[preview_cols].head())

    return cleaned_df


if __name__ == "__main__":
    process_and_save()
