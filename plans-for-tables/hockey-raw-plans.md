# Raw layer plan (Phase 1)

Schema: `raw`. One row = one API response, stored unchanged as `jsonb`.
Keys come from the **request** (what I asked the API for), not the payload.
All loads are idempotent upserts: `ON CONFLICT (<pk>) DO UPDATE SET payload = EXCLUDED.payload, loaded_at = now()`.

## `raw.game_center_response`

- **Grain:** one response per game per endpoint
- **Load:** daily; only games with `gameState = 'OFF'`
- **Upsert:** `ON CONFLICT (endpoint, game_id) DO UPDATE`

| column    | type        | constraints               | notes                                              |
|-----------|-------------|---------------------------|----------------------------------------------------|
| endpoint  | text        | PK                        | `play_by_play`, `boxscore`, `shift_chart_data`      |
| game_id   | text        | PK                        | e.g. `2026020001`                                  |
| loaded_at | timestamptz | NOT NULL, DEFAULT now()   | set explicitly on update                           |
| payload   | jsonb       | NOT NULL                  |                                                    |

## `raw.teams_list_response`

- **Grain:** one league snapshot per season
- **Load:** once per season (near season start); reruns overwrite that season's row
- **Upsert:** `ON CONFLICT (season) DO UPDATE`

| column    | type        | constraints               | notes                                  |
|-----------|-------------|---------------------------|----------------------------------------|
| season    | text        | PK                        | supplied by me, e.g. `20262027`        |
| endpoint  | text        | NOT NULL                  | `teams`; for the record only           |
| loaded_at | timestamptz | NOT NULL, DEFAULT now()   |                                        |
| payload   | jsonb       | NOT NULL                  |                                        |

## `raw.teams_schedule_response`

- **Grain:** one schedule per team per season
- **Load:** daily (postponements change schedules)
- **Upsert:** `ON CONFLICT (team_abbr, season) DO UPDATE`

| column    | type        | constraints               | notes                                  |
|-----------|-------------|---------------------------|----------------------------------------|
| team_abbr | text        | PK                        | e.g. `TOR`, as passed to the API       |
| season    | text        | PK                        | e.g. `20262027`                        |
| endpoint  | text        | NOT NULL                  | `team_season_schedule`; for the record |
| loaded_at | timestamptz | NOT NULL, DEFAULT now()   |                                        |
| payload   | jsonb       | NOT NULL                  |                                        |

## Notes

- PK columns are automatically NOT NULL.
- `DEFAULT now()` only fires on INSERT; the upsert must set `loaded_at = now()` itself.
- `DO UPDATE` (not `DO NOTHING`) so empty shift payloads (`{"data": [], "total": 0}`) can be replaced if the NHL fills them in later.
