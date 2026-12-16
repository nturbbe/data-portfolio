#!/usr/bin/env python3
"""
Generate SYNTHETIC gaming data for the Discord Gaming squad side project.

All data is invented with a fixed random seed (42). It is NOT real Discord
data, NOT real user data, and NOT production data. Names, games, publishers,
countries and behaviour are fictional.

Output (data/raw/):
  users.csv                  ~5,000 users
  games.csv                  20 games
  sessions.csv               ~60,000 sessions over 90 days
  experiment_assignments.csv 1 row per user (A/B: new game-recommendation shelf)

Design notes
------------
* 90-day window: 2026-09-01 to 2026-11-29 (inclusive).
* Experiment: "game_recommendation_shelf_v1", assignment 2026-10-15
  (day 45). Treatment users are more likely to play their recommended
  game after that date, so the experiment effect is *generated* in the
  sessions and then *measured* by the dbt mart — it is not hard-coded
  as an outcome column.
* Conversion (mart_experiment_results) = played the recommended game
  at least once in the 14 days after assignment.

Usage:
    python3 scripts/generate_synthetic_data.py [--seed 42] [--out data/raw]
"""
import argparse
import csv
import math
import os
import random
from datetime import date, timedelta

SEED = 42
START = date(2026, 9, 1)
END = date(2026, 11, 29)  # 90 days inclusive
N_USERS = 5_000
N_GAMES = 20
TARGET_SESSIONS = 60_000
EXPERIMENT_START = date(2026, 10, 15)
EXPERIMENT_NAME = "game_recommendation_shelf_v1"

GAMES = [
    ("G01", "Starforge Odyssey", "RPG", "Nebula Forge", 2023, 0),
    ("G02", "Pixel Kart Rally", "Racing", "BitLane Studios", 2024, 1),
    ("G03", "Shadow Tactics: Ember", "Strategy", "Ironwood Games", 2022, 0),
    ("G04", "Dungeon Delvers Co-op", "RPG", "Lantern Works", 2024, 1),
    ("G05", "Apex Skirmish", "Shooter", "Vortex Interactive", 2023, 1),
    ("G06", "Cozy Farm Valley", "Simulation", "Sunpatch Games", 2021, 0),
    ("G07", "Neon Drift Nights", "Racing", "BitLane Studios", 2025, 1),
    ("G08", "Crystal Clash Arena", "MOBA", "Vortex Interactive", 2022, 1),
    ("G09", "Haunted Manor Mystery", "Puzzle", "Lantern Works", 2023, 0),
    ("G10", "Skybound Explorers", "Adventure", "Nebula Forge", 2024, 0),
    ("G11", "BattleForge Royale", "Shooter", "Ironwood Games", 2025, 1),
    ("G12", "Mech Wars: Titanfall", "Strategy", "Vortex Interactive", 2021, 0),
    ("G13", "Tiny Heroes Idle", "Idle", "Sunpatch Games", 2024, 1),
    ("G14", "Rhythm Rush Live", "Music", "BitLane Studios", 2023, 1),
    ("G15", "Galactic Traders", "Simulation", "Nebula Forge", 2022, 0),
    ("G16", "Zombie Hollow Survival", "Survival", "Ironwood Games", 2024, 1),
    ("G17", "Chess Masters Online", "Board", "Lantern Works", 2020, 1),
    ("G18", "Dragon Pals Adventure", "Adventure", "Sunpatch Games", 2025, 1),
    ("G19", "Turbo Soccer Stars", "Sports", "Vortex Interactive", 2023, 1),
    ("G20", "Mystic Card Duel", "Card", "Nebula Forge", 2024, 1),
]

COUNTRIES = ["US", "CA", "GB", "DE", "JP", "BR", "AU", "FR", "KR", "MX"]
COUNTRY_WEIGHTS = [0.42, 0.08, 0.09, 0.07, 0.08, 0.06, 0.05, 0.05, 0.05, 0.05]
AGE_GROUPS = ["13-17", "18-24", "25-34", "35-44", "45+"]
AGE_WEIGHTS = [0.12, 0.38, 0.30, 0.14, 0.06]
PLATFORMS = ["desktop", "mobile", "console"]
PLATFORM_WEIGHTS = [0.55, 0.30, 0.15]
DEVICES = ["desktop", "mobile", "console"]


def lognormal(rng, median, sigma):
    return rng.lognormvariate(math.log(median), sigma)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)

    days = [(START + timedelta(days=i)) for i in range((END - START).days + 1)]
    assert len(days) == 90, len(days)

    # --- games -------------------------------------------------------------
    with open(os.path.join(out_dir, "games.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game_id", "game_name", "genre", "publisher",
                    "release_year", "is_free_to_play", "avg_rating"])
        for gid, name, genre, pub, year, free in GAMES:
            w.writerow([gid, name, genre, pub, year, free,
                        round(rng.uniform(3.6, 4.8), 1)])

    # --- users -------------------------------------------------------------
    users = []  # dicts, kept in memory for session generation
    game_ids = [g[0] for g in GAMES]
    game_genre = {g[0]: g[2] for g in GAMES}
    for i in range(1, N_USERS + 1):
        user_id = f"U{i:05d}"
        # Sign up any time in the 120 days before END, but at least 1 day
        # before the window ends so everyone can have sessions.
        signup = END - timedelta(days=rng.randint(1, 180))
        # Favourite genre drives game choice; recommended game is in a
        # *different* genre the user has not played much (the shelf's job).
        fav_genre = rng.choices(
            sorted(set(game_genre.values())),
            weights=[0.14, 0.10, 0.10, 0.09, 0.09, 0.08, 0.07, 0.07, 0.06, 0.06, 0.05, 0.04, 0.03, 0.02],
            k=1)[0]
        rec_candidates = [g for g in game_ids if game_genre[g] != fav_genre]
        recommended = rng.choice(rec_candidates)
        group = "treatment" if rng.random() < 0.5 else "control"
        users.append({
            "user_id": user_id,
            "signup_date": signup,
            "country": rng.choices(COUNTRIES, weights=COUNTRY_WEIGHTS, k=1)[0],
            "age_group": rng.choices(AGE_GROUPS, weights=AGE_WEIGHTS, k=1)[0],
            "platform": rng.choices(PLATFORMS, weights=PLATFORM_WEIGHTS, k=1)[0],
            "fav_genre": fav_genre,
            "experiment_group": group,
            "recommended_game_id": recommended,
        })

    with open(os.path.join(out_dir, "users.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "signup_date", "country", "age_group",
                    "platform", "experiment_group", "recommended_game_id"])
        for u in users:
            w.writerow([u["user_id"], u["signup_date"].isoformat(), u["country"],
                        u["age_group"], u["platform"], u["experiment_group"],
                        u["recommended_game_id"]])

    with open(os.path.join(out_dir, "experiment_assignments.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "experiment_name", "experiment_group",
                    "assignment_date", "recommended_game_id"])
        for u in users:
            w.writerow([u["user_id"], EXPERIMENT_NAME, u["experiment_group"],
                        EXPERIMENT_START.isoformat(), u["recommended_game_id"]])

    # --- sessions ----------------------------------------------------------
    # Activity level per user: heavy tail — ~10% of users drive ~40% of sessions.
    fav_games = {g: [gid for gid in game_ids if game_genre[gid] == g] for g in set(game_genre.values())}
    rows = []
    session_id = 0
    # Pre-compute a per-user session count that sums to ~TARGET_SESSIONS.
    weights = []
    for u in users:
        # lognormal activity weight
        weights.append(lognormal(rng, 1.0, 1.0))
    total_w = sum(weights)
    counts = [max(0, round(w / total_w * TARGET_SESSIONS)) for w in weights]
    # Adjust to hit the target closely by trimming/adding on the heaviest users.
    diff = TARGET_SESSIONS - sum(counts)
    order = sorted(range(len(users)), key=lambda i: weights[i], reverse=True)
    j = 0
    while diff > 0:
        counts[order[j % len(order)]] += 1
        diff -= 1
        j += 1
    while diff < 0:
        idx = order[j % len(order)]
        if counts[idx] > 0:
            counts[idx] -= 1
            diff += 1
        j += 1

    for u, n in zip(users, counts):
        if n == 0:
            continue
        # Sessions only on/after the later of window start and signup.
        first_day = max(START, u["signup_date"])
        available = [d for d in days if d >= first_day]
        if not available:
            continue
        for _ in range(n):
            session_id += 1
            d = rng.choice(available)
            # Game choice: favourite genre most days; after the experiment
            # starts, treatment users have a boosted chance of playing
            # their recommended game (the shelf effect, generated here).
            if d >= EXPERIMENT_START and u["experiment_group"] == "treatment" \
                    and rng.random() < 0.30:
                game_id = u["recommended_game_id"]
            elif rng.random() < 0.65:
                game_id = rng.choice(fav_games[u["fav_genre"]])
            else:
                game_id = rng.choice(game_ids)
            duration = int(max(5, min(240, lognormal(rng, 42, 0.7))))
            # Messages/voice scale with duration, with noise.
            messages = int(max(0, rng.gauss(duration * 0.25, 6)))
            voice = int(max(0, min(duration, rng.gauss(duration * 0.45, 12))))
            hour = int(rng.choices(range(24), weights=[
                1, 1, 1, 1, 1, 1, 2, 3, 4, 5, 6, 6, 6, 6, 7, 8, 10, 12, 12, 10, 8, 6, 4, 2], k=1)[0])
            rows.append([f"S{session_id:07d}", u["user_id"], game_id,
                         d.isoformat(), hour, duration, messages, voice,
                         rng.choices(DEVICES, weights=PLATFORM_WEIGHTS, k=1)[0]])

    rng.shuffle(rows)
    # Re-number session ids after shuffle so ids are not ordered by user.
    for i, r in enumerate(rows, start=1):
        r[0] = f"S{i:07d}"

    with open(os.path.join(out_dir, "sessions.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["session_id", "user_id", "game_id", "session_date",
                    "session_start_hour", "duration_minutes", "messages_sent",
                    "voice_minutes", "device"])
        w.writerows(rows)

    print(f"seed={args.seed}")
    print(f"users: {len(users)}")
    print(f"games: {len(GAMES)}")
    print(f"sessions: {len(rows)} (target {TARGET_SESSIONS})")
    print(f"experiment: {EXPERIMENT_NAME} assigned {EXPERIMENT_START}, "
          f"treatment={sum(1 for u in users if u['experiment_group']=='treatment')}, "
          f"control={sum(1 for u in users if u['experiment_group']=='control')}")
    print(f"window: {START} to {END} ({len(days)} days)")
    print(f"wrote CSVs to {out_dir}/")


if __name__ == "__main__":
    main()
