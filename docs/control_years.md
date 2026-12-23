# Control years: design

This file was committed before any 2019 or 2021 ship data was downloaded. The 2020 result was already known: t = 0.124 for June against July.

## Question

New shipping routes started in Kattegat on 1 July 2020. Is the difference between June and July bigger in 2020 than in 2019 and 2021, when no such change was made on 1 July?

## Dates

| Year | June group | July group | Routes |
|---|---|---|---|
| 2019 | 3-30 June | 1-28 July | old in both months |
| 2020 | 3-30 June | 1-28 July | changed on 1 July |
| 2021 | 3-30 June | 1-28 July | new in both months |

Each group is 28 days in a row, so it has four of every weekday. 3 June and 1 July fall on the same weekday, so the weeks match too. A test checks this.

Each year also gets two checks inside a month: 3-16 against 17-30 June, and 1-14 against 15-28 July.

## Settings, the same as for 2020

- Area: 110 by 190 cells of 2 km, lower left corner at 540000, 6030000 in EPSG:25832.
- Smoothing: sigma of 1 cell.
- Ships: cargo ships and tankers, 1 knot or faster, one position per ship per minute.
- Ship numbers are replaced with a keyed hash on read. The key is deleted at the end.
- Test: `compare()` with 9999 shuffles and seed 7. Days are shuffled within weekdays. Weeks are blocks of seven days from the first day of the group, shuffled without strata.

## What is reported

For each year: ships per day, days used, t, p by day and p by week, and the same for the two checks. The main result is t for June against July in the three years. Three years are too few for a significance test between years, so there is none.

## How the outcome will be read

The cutoffs are a judgement, chosen before the data was seen.

- **2020 clearly larger:** its t is at least 1.5 times the larger of the other two. This fits a route effect. It does not prove one, because COVID also affected 2020.
- **Similar:** its t is at most 1.2 times the smaller of the other two. A June to July change of this size is then normal, and no claim is made about the routes.
- **Mixed:** anything else. The README will say so.

## Missing or odd days

- The columns must match the 2020 files. If they do not, the run stops.
- A missing day is never filled in. The run stops and names it. If the source does not have the day, that day and its partner in the other group are left out, the week test leaves out both weeks, and the README says so.
- A day with fewer than half the median number of positions for its year is named in the results and kept.
