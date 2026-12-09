# API reference

Generated from `openapi.json`. The interactive API is available at `/docs` when the backend is running.

## `GET /api/health`

Health

## `GET /api/meta`

Meta

## `GET /api/search`

Search

Parameters: `q` (query), `mode` (query), `area` (query), `subtopic` (query), `year_from` (query), `year_to` (query), `bench_min` (query), `tier` (query), `treated` (query), `has_ai` (query), `sort` (query), `page` (query), `per_page` (query).

## `GET /api/cases/{case_pk}`

Get Case

Parameters: `case_pk` (path).

## `GET /api/cases/{case_pk}/passages`

Passages

Parameters: `case_pk` (path), `kind` (query), `offset` (query), `limit` (query).

## `GET /api/cases/{case_pk}/citations`

Citations

Parameters: `case_pk` (path), `direction` (query), `label` (query), `offset` (query), `limit` (query), `sort` (query).

## `GET /api/cases/{case_pk}/similar`

Similar

Parameters: `case_pk` (path).

## `GET /api/topics`

Topics

## `GET /api/topics/{area_id}`

Area Topics

Parameters: `area_id` (path).

## `GET /api/topics/{subtopic_key}/cases`

Topic Cases

Parameters: `subtopic_key` (path), `sort` (query), `offset` (query), `limit` (query).

## `GET /api/cases/{case_pk}/graph`

Graph

Parameters: `case_pk` (path), `depth` (query), `labels` (query), `max_nodes` (query).

## `GET /api/compare`

Compare

Parameters: `ids` (query).

## `GET /api/timeline`

Timeline

Parameters: `case` (query), `subtopic` (query), `topic` (query), `direction` (query), `labels` (query), `depth` (query), `top` (query), `max_nodes` (query).

## `GET /api/divergences`

Divergences

Parameters: `area` (query), `subtopic` (query), `offset` (query), `limit` (query).
