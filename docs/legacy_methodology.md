# Preserved historical methodology and limitations

The following decisions describe the original implementation, not recommendations for a replacement algorithm. They are protected by regression or characterization tests. Changes to correlation logic require explicit approval and operational validation.

| ID | Historical behavior | Implication |
|---|---|---|
| AC-01 | Interval membership uses `Created < interval_end` while graph timestamp lookup uses `Created <= row.end` | A repeated identifier created exactly at the boundary can change the timestamp chosen for an existing active identifier. |
| AC-02 | Edge increments accumulate in every eligible active interval | Longer overlapping alarms can contribute repeatedly; weights are not independent incident counts. |
| AC-03 | Rarity filtering counts each identifier column independently | A rare composite tuple may survive if its individual column values are frequent. |
| AC-04 | Spectral search considers embedding dimensions and subdivisions of eligible communities, selecting by silhouette | Subdivision and the chosen geometry need not correspond to operational incident groups. |
| AC-05 | Temporal gap <=30 seconds gives weight 2, 30–60 seconds interpolates linearly, >=60 seconds gives zero | A fixed historical heuristic, not a learned or calibrated probability. |
| AC-12 | Event boundary is a gap strictly greater than 30 minutes between consecutive creation timestamps | Nearby distinct incidents may merge; long gaps may split related incidents. |
| AC-13 | Identifiers without qualifying positive relationships can be excluded | Assignment coverage must be reported separately; absence from a group is not proof of independence. |

## Other important semantics

Timestamps are coerced to UTC, required missing values are removed, duplicate alarm IDs keep the last row after sorting creation and update timestamps, and missing clear times use the 75th percentile of positive observed durations (five minutes if none), capped by the maximum duration. The default maximum duration is 30 minutes and minimum is 5 seconds. The lookback uses the latest update and a strict clear-time cutoff. Support uses the full fixed interval grid including empty windows.

Louvain searches configured resolutions and scores each candidate using modularity at the library's default scoring resolution. Below the configured modularity threshold the original component is retained. The spectral stage uses nearest-neighbor embedding and clustering, searches candidates with a fixed seed, and falls back when no valid candidate is found. Connected partition processing removes isolates. These choices remain unchanged.

## Engineering and evaluation scope

Repeated interval scans, pairwise edge accumulation and dense spectral matrices can be expensive. No optimization or alternative algorithm was adopted during cleanup; the original benchmark measures only a fixed-size graph. The challenging synthetic experiment reveals substantial over-grouping (pairwise precision 26.47%), despite recovering all planted positive pairs. No real-world claim follows from the clean scenario's perfect metrics.

Future work would need authorized operational datasets, incident definitions and customer feedback before changing similarity weights, support thresholds, clustering methods or event boundaries. Root cause, streaming and production deployment are explicitly outside this project scope.
