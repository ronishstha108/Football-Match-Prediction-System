"""
ml/feature_engineering.py
-------------------------
Phase 4: Feature Engineering Module

This module takes the cleaned match dataset ('dataset/cleaned_matches.csv')
and generates historical/rolling features for every match using ONLY information
available prior to that match date (preventing data leakage).

Generated Features:
- Form (Points in last 5 matches)
- Average goals scored & conceded (last 5 matches)
- Home venue win rate & Away venue win rate
- Average shots & shots on target (last 5 matches)
- Average corners & fouls (last 5 matches)
- Head-to-Head historical record (previous encounters)
- Target variable encoded: H -> 0, D -> 1, A -> 2
"""

import os
import pandas as pd
import numpy as np


# Target mapping for Multiclass Logistic Regression
TARGET_MAP = {"H": 0, "D": 1, "A": 2}
TARGET_NAMES = {0: "Home Win", 1: "Draw", 2: "Away Win"}


def get_team_history_before_match(df_matches, team_name, match_date, n_matches=5):
    """
    Returns the last `n_matches` played by a specific team (either home or away)
    strictly before the given `match_date`.
    """
    # Filter matches where team played either home or away BEFORE this match
    past = df_matches[
        ((df_matches["HomeTeam"] == team_name) | (df_matches["AwayTeam"] == team_name))
        & (df_matches["Date"] < match_date)
    ].sort_values(by="Date", ascending=True)

    if past.empty:
        return past

    # Return at most the last `n_matches`
    return past.tail(n_matches)


def calculate_team_rolling_stats(past_matches, team_name):
    """
    Calculates rolling statistics over the provided past matches for a team:
    - Points earned (Win = 3, Draw = 1, Loss = 0)
    - Goals scored and conceded
    - Shots and shots on target
    - Corners and fouls
    """
    if past_matches.empty:
        # Default neutral baseline values for first games with no history
        return {
            "form_pts": 0.0,
            "avg_goals_for": 0.0,
            "avg_goals_against": 0.0,
            "avg_shots": 0.0,
            "avg_shots_target": 0.0,
            "avg_corners": 0.0,
            "avg_fouls": 0.0,
        }

    points = 0
    goals_for = 0
    goals_against = 0
    shots = 0
    shots_target = 0
    corners = 0
    fouls = 0
    total = len(past_matches)

    for _, row in past_matches.iterrows():
        is_home = (row["HomeTeam"] == team_name)

        if is_home:
            gf = row["FTHG"]
            ga = row["FTAG"]
            res = row["FTR"]
            sh = row["HS"]
            sot = row["HST"]
            cr = row["HC"]
            fl = row["HF"]
        else:
            gf = row["FTAG"]
            ga = row["FTHG"]
            # Result from away team's perspective
            res = "W" if row["FTR"] == "A" else ("D" if row["FTR"] == "D" else "L")
            sh = row["AS"]
            sot = row["AST"]
            cr = row["AC"]
            fl = row["AF"]

        goals_for += gf
        goals_against += ga
        shots += sh
        shots_target += sot
        corners += cr
        fouls += fl

        # Calculate points
        if (is_home and res == "H") or (not is_home and res == "W"):
            points += 3
        elif res == "D":
            points += 1

    return {
        "form_pts": float(points),
        "avg_goals_for": round(goals_for / total, 2),
        "avg_goals_against": round(goals_against / total, 2),
        "avg_shots": round(shots / total, 2),
        "avg_shots_target": round(shots_target / total, 2),
        "avg_corners": round(corners / total, 2),
        "avg_fouls": round(fouls / total, 2),
    }


def calculate_venue_win_rate(df_matches, team_name, match_date, is_home=True):
    """
    Calculates team's historical win rate at venue (Home or Away) before `match_date`.
    """
    if is_home:
        venue_matches = df_matches[
            (df_matches["HomeTeam"] == team_name) & (df_matches["Date"] < match_date)
        ]
        if venue_matches.empty:
            return 0.40  # League average prior default
        wins = (venue_matches["FTR"] == "H").sum()
    else:
        venue_matches = df_matches[
            (df_matches["AwayTeam"] == team_name) & (df_matches["Date"] < match_date)
        ]
        if venue_matches.empty:
            return 0.25  # League average prior default
        wins = (venue_matches["FTR"] == "A").sum()

    return round(float(wins / len(venue_matches)), 3)


def calculate_head_to_head(df_matches, home_team, away_team, match_date):
    """
    Calculates historical head-to-head outcomes between these two teams before `match_date`.
    """
    h2h = df_matches[
        (
            ((df_matches["HomeTeam"] == home_team) & (df_matches["AwayTeam"] == away_team))
            | ((df_matches["HomeTeam"] == away_team) & (df_matches["AwayTeam"] == home_team))
        )
        & (df_matches["Date"] < match_date)
    ]

    if h2h.empty:
        return {"h2h_home_wins": 0, "h2h_away_wins": 0, "h2h_draws": 0}

    home_wins = 0
    away_wins = 0
    draws = 0

    for _, row in h2h.iterrows():
        if row["FTR"] == "D":
            draws += 1
        elif row["HomeTeam"] == home_team:
            if row["FTR"] == "H":
                home_wins += 1
            else:
                away_wins += 1
        elif row["HomeTeam"] == away_team:
            if row["FTR"] == "H":
                away_wins += 1
            else:
                home_wins += 1

    return {
        "h2h_home_wins": home_wins,
        "h2h_away_wins": away_wins,
        "h2h_draws": draws,
    }


def build_features(df_cleaned):
    """
    Iterates through each match chronologically and calculates all features.
    """
    print(f"[INFO] Engineering features for {len(df_cleaned)} matches...")

    # Ensure Date is datetime
    df_cleaned["Date"] = pd.to_datetime(df_cleaned["Date"])
    df_cleaned = df_cleaned.sort_values(by="Date").reset_index(drop=True)

    feature_rows = []

    for idx, row in df_cleaned.iterrows():
        match_date = row["Date"]
        home_team = row["HomeTeam"]
        away_team = row["AwayTeam"]

        # 1. Past matches for Home and Away teams (last 5)
        home_past = get_team_history_before_match(df_cleaned, home_team, match_date, n_matches=5)
        away_past = get_team_history_before_match(df_cleaned, away_team, match_date, n_matches=5)

        # 2. Rolling stats
        home_stats = calculate_team_rolling_stats(home_past, home_team)
        away_stats = calculate_team_rolling_stats(away_past, away_team)

        # 3. Venue win rates
        home_win_rate = calculate_venue_win_rate(df_cleaned, home_team, match_date, is_home=True)
        away_win_rate = calculate_venue_win_rate(df_cleaned, away_team, match_date, is_home=False)

        # 4. Head-to-Head
        h2h = calculate_head_to_head(df_cleaned, home_team, away_team, match_date)

        # Build feature dictionary for this match
        feat = {
            # Metadata
            "Date": match_date,
            "Season": row["Season"],
            "HomeTeam": home_team,
            "AwayTeam": away_team,
            # Features
            "home_form_pts": home_stats["form_pts"],
            "away_form_pts": away_stats["form_pts"],
            "home_avg_goals_for": home_stats["avg_goals_for"],
            "away_avg_goals_for": away_stats["avg_goals_for"],
            "home_avg_goals_against": home_stats["avg_goals_against"],
            "away_avg_goals_against": away_stats["avg_goals_against"],
            "home_win_rate": home_win_rate,
            "away_win_rate": away_win_rate,
            "home_avg_shots": home_stats["avg_shots"],
            "away_avg_shots": away_stats["avg_shots"],
            "home_avg_shots_target": home_stats["avg_shots_target"],
            "away_avg_shots_target": away_stats["avg_shots_target"],
            "home_avg_corners": home_stats["avg_corners"],
            "away_avg_corners": away_stats["avg_corners"],
            "home_avg_fouls": home_stats["avg_fouls"],
            "away_avg_fouls": away_stats["avg_fouls"],
            "h2h_home_wins": h2h["h2h_home_wins"],
            "h2h_away_wins": h2h["h2h_away_wins"],
            "h2h_draws": h2h["h2h_draws"],
            # Target
            "target": TARGET_MAP[row["FTR"]],
        }
        feature_rows.append(feat)

        if (idx + 1) % 380 == 0:
            print(f"  - Processed match {idx + 1}/{len(df_cleaned)}...")

    df_features = pd.DataFrame(feature_rows)
    return df_features


def generate_and_save_features():
    """
    Loads cleaned data, runs feature engineering, and saves 'features.csv'.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(base_dir, "..", "dataset", "cleaned_matches.csv")
    output_path = os.path.join(base_dir, "..", "dataset", "features.csv")

    print("=" * 65)
    print("PHASE 4: FEATURE ENGINEERING MODULE EXECUTION")
    print("=" * 65)

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Cleaned dataset not found at {input_path}. Run data_processing.py first.")

    df_cleaned = pd.read_csv(input_path)
    df_features = build_features(df_cleaned)

    # Save to dataset folder
    df_features.to_csv(output_path, index=False)
    print(f"\n[SUCCESS] Features dataset saved to: {output_path}")
    print(f"[INFO] Total match samples: {len(df_features)}")
    print(f"[INFO] Feature columns count: {len(df_features.columns) - 5} (excluding metadata & target)")
    print("=" * 65)

    print("\nSample Engineered Features (first 3 rows):")
    sample_display_cols = [
        "HomeTeam", "AwayTeam", "home_form_pts", "away_form_pts",
        "home_avg_goals_for", "away_avg_goals_for", "home_win_rate", "target"
    ]
    print(df_features[sample_display_cols].head(3))

    return df_features


if __name__ == "__main__":
    generate_and_save_features()
