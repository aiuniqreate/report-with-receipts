# Fields

## Facts: use exactly one kind each

| Kind | Example | Result |
|---|---|---|
| `sum` | `"sum": "spend"` | Adds a column. Blank cells are skipped and reported; text stops the build |
| `count` | `"count": true` | Number of matching rows |
| `divide` | `"divide": ["spend", "orders"]` | First ÷ second. Never divides by zero |
| `change` | `"change": ["now", "before"]` | (now − before) ÷ before |
| `minus` | `"minus": ["now", "before"]` | now − before |

`sum` and `count` can also take `"data"` (which file, if there are several), `"where"`, and `"zero_ok": true` when no matching rows is the true answer.

## where

`"where": {"column": rule}`. Several columns must all match.

| Rule | Meaning |
|---|---|
| `"Meta"` or `{"is": "Meta"}` | Exactly this, including capitals |
| `{"not": "Test"}` | Anything else |
| `{"in": ["A", "B"]}` | One of these |
| `{"from": "2026-11-01", "to": "2026-11-30"}` | Both ends included. Dates must be year-month-day; numbers work too |
| `{"has": "brand"}` | Contains this, any capitals |

## format

`whole` 1,234 · `decimal` 12.34 · `money` $12.34 · `money0` $12 · `percent` 12.3% · `change` +12.3% · `times` 3.20x

Rounding happens only when a number is shown. Later sums use the exact value.

## The report

| Field | Meaning |
|---|---|
| `title`, `summary` | The finding, and two or three sentences |
| `for`, `period`, `by` | Small line at the top. **Not checked**, so keep claims out of it |
| `currency`, `color` | `"£"`, `"#1f6f5c"` |
| `data` | `{"ads": "ads.csv"}`, read from where report.json is |
| `hide_columns` | Columns left out of the file |
| `allow` | `{"2026": "the year"}`. Shown to the reader at the bottom |
| `sections` | A list. Each can have `title`, `cards` (fact names), `text`, `bars` (`title`, `facts`), `list` and `note` |

Text allows `**bold**` and a blank line for a new paragraph.
