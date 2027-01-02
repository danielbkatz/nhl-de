"""Fetch NHL API responses and cache them as JSON under data/raw/<game_id>/<endpoint>.json.

Run: uv run python -m ingest.fetch --year 20262027
"""

from nhlpy import NHLClient
import json, os, pathlib
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Any, Literal
import json, os, pathlib, time
import argparse


RAW_DIR = Path(__file__).resolve().parent.parent/ "data" / "raw"

client=NHLClient()

def get_teams_json():
    """Return the current league's teams (assembled by nhlpy from standings + franchises)."""
    teams_json = client.teams.teams()
    return teams_json

def get_teams_abbr():
    """Return the abbreviation (e.g. "TOR") of every current team."""
    teams_json = get_teams_json()
    teams_df = pd.json_normalize(teams_json)
    team_abbr_list = list(teams_df['abbr'])
    return team_abbr_list


def get_team_schedule_json(team_abbr, year):
    """Return the list of games in one team's season schedule.

    Args:
        team_abbr: Team abbreviation, e.g. "TOR".
        year: Season string, e.g. "20262027".
    """
    team_schedule_json = client.schedule.team_season_schedule(team_abbr, year)["games"]
    return team_schedule_json


def get_game_ids(team_abbr, year):
    """Return the IDs of one team's games that are official (gameState "OFF")."""
    team_schedule_json = get_team_schedule_json(team_abbr, year)
    team_schedule_df = pd.json_normalize(team_schedule_json)
    game_ids = list(team_schedule_df[team_schedule_df["gameState"]=="OFF"]["id"])
    return game_ids


def get_all_game_ids(year):
    """Return the sorted, de-duplicated IDs of every official game in a season.

    Each game appears in both teams' schedules, so IDs are de-duplicated.
    Sleeps 1 second after each team's schedule call.
    """
    teams_abbr_list = get_teams_abbr()

    team_schedule_json_list = []

    for team in teams_abbr_list:
        game_ids =  get_game_ids(team, year)
        team_schedule_json_list.extend(game_ids)
        time.sleep(1)


    return sorted(set(team_schedule_json_list))
        


def game_center_call( 
                      game:int | str, 
                      save: bool = False, 
                      cache_dir:Path | None = None, 
                      file_name:Literal["play_by_play", "boxscore", "shift_chart_data"]="play_by_play"
                      ) -> dict[str, Any]:
    """Return one game-center response, reading from the cache when possible.

    If cache_dir is given and <cache_dir>/<game>/<file_name>.json exists, it is
    read from disk and the API is not called. Otherwise the API is called (then
    a 1-second sleep), and with save=True the response is written atomically
    (a .tmp file, then renamed).

    Args:
        game: NHL game ID, e.g. 2026020001.
        save: Write the response to the cache. Requires cache_dir.
        cache_dir: Root of the cache, e.g. RAW_DIR. None = don't use a cache.
        file_name: Which endpoint to call; also the cached file's name.

    Returns:
        The API response as a dict.

    Raises:
        ValueError: If file_name isn't a known endpoint, or save=True without cache_dir.
    """
    methods = {"play_by_play": client.game_center.play_by_play,
               "boxscore": client.game_center.boxscore,
               "shift_chart_data": client.game_center.shift_chart_data}

    if file_name not in methods:
        raise ValueError(f"Filename {file_name} not either {list(methods.keys())}")

    if save and cache_dir is None:
        raise ValueError("You cannot save without providing a file path/cache_dir")
    
    game_str = str(game)

    if cache_dir is not None:
        path = cache_dir/ game_str / f"{file_name}.json"
    
        if path.exists():
            with open(path) as f:
                game_json = json.load(f)
            return game_json

    
    game_json = methods[file_name](game_str)
    time.sleep(1)

    if save:
        path.parent.mkdir(parents=True, exist_ok=True)

        tmp = path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(game_json, f, indent=4, ensure_ascii=False)
        tmp.replace(path) 

    return game_json



def parse_args():
    """Parse command-line arguments (--year)."""
    parser = argparse.ArgumentParser(description="provide year variables largely for testing")
    parser.add_argument("--year", required=True)

    args = parser.parse_args()
    return args


def main():
    """Fetch and cache all three game-center endpoints for every official game in the season."""
    args = parse_args()
    year = args.year

    method_list = ["play_by_play", "boxscore", "shift_chart_data"]

    game_ids = get_all_game_ids(year)
    
    for game_id in game_ids:
        for endpoint in method_list:
            game_center_call(
                                game = game_id,
                                save=True, 
                                cache_dir=RAW_DIR,
                                file_name=endpoint 
                                )




if __name__ == "__main__":
    main()



