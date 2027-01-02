CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.game_center_response (
    endpoint text NOT NULL,
    game_id text NOT NULL,
    loaded_at timestamptz DEFAULT now() NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (endpoint, game_id)

);

CREATE TABLE IF NOT EXISTS raw.teams_list_response (
    season text NOT NULL,
    endpoint text NOT NULL,
    loaded_at timestamptz DEFAULT now() NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (season)
);

CREATE TABLE IF NOT EXISTS raw.teams_schedule_response (
    team_abbr text NOT NULL,
    season text NOT NULL,
    endpoint text NOT NULL,
    loaded_at timestamptz DEFAULT now() NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (team_abbr, season) 
);

