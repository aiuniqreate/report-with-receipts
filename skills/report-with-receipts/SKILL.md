---
name: report-with-receipts
description: Write a client or team report from CSV exports (ads, sales, analytics, finance, surveys) where every number is worked out by a script and can be clicked to show the exact rows behind it. Refuses to build if a figure was typed by hand. Use for a monthly client report, marketing or ads report, KPI report, sales summary or board update from data files, or when the user says "no made-up numbers", "make sure the numbers are right", "a report the client can check". Not for live dashboards, and not for text with no data behind it.
license: MIT
---

# Report with receipts

You write the words. The script works out every number. You never type a figure yourself, not even one you are sure about. That rule is the whole point.

Needs Python 3.9+. Nothing to install, and no data leaves the computer.

## 1. Look at the data first

```bash
python3 <this skill>/scripts/receipts.py look ads.csv orders.csv
```

It lists every column, its range and its problems. Deal with each `<<` line before you go on:

- **Total row:** remove it in a copy, or everything counts twice.
- **Duplicate rows:** ask the user whether they are real.
- **Spelled two ways:** list both spellings with `in`, or ask.
- **Not numbers:** find out what the cell means. Never guess.

Never edit the user's original file. Work on a copy and say what you changed.

## 2. Agree what the numbers mean

Settle these before writing, because a correct sum of the wrong thing is still wrong:

- What dates does the report cover, and what is it compared with? Compare equal periods, or say they are not equal.
- Which column is the truth for money and orders? Ad platforms and shops count differently.
- What did the reader ask for? Answer that first.

If you can work it out from the files, do, and state it in the report. Ask only about what truly changes the answer.

## 3. Name the facts

Copy [example/report.json](example/report.json). Each number is a fact with a name:

```json
"spend":          {"label": "Ad spend", "sum": "spend", "where": {"date": {"from": "2026-11-01", "to": "2026-11-30"}}, "format": "money0"},
"orders":         {"label": "Orders", "sum": "orders", "where": {"campaign": {"in": ["Brand", "brand"]}}},
"cost_per_order": {"label": "Cost per order", "divide": ["spend", "orders"], "format": "money"},
"growth":         {"label": "Change in orders", "change": ["orders", "orders_before"]}
```

Kinds, filters, formats and page parts are in [references/fields.md](references/fields.md).

```bash
python3 <this skill>/scripts/receipts.py facts report.json
```

Read the list. Does each value make sense next to the others? Check one total against the original file or the tool it came from. **Average of averages is always wrong:** divide the two totals.

## 4. Write it

Use `{{spend}}` wherever a number goes. Then:

- The title is the finding, not the topic: "Orders rose {{growth}}, driven by creator videos", not "November report".
- Lead with what changed, then why, then what to do. Three to five sections.
- Say what the data shows. "Orders rose after the new videos started" is safe. "Because of" needs proof.
- Include the bad news, and give it the same space.
- End with actions a person can take this week.
- In a `note`, say what the data cannot tell them.

Words count as claims too: "most", "doubled" and "half" are stopped until they are facts, or are explained in `allow` with a reason the reader will see.

## 5. Build and check

```bash
python3 <this skill>/scripts/receipts.py build report.json --out report.html
```

If it stops, fix the cause. Do not put a real figure in `allow` to get past it; `allow` is for things like a year or a product name.

Then open the page and click three numbers. Read the whole report once as the client, asking "is that true?" at each sentence. The script proves the numbers, not your reasoning.

## 6. Before it is shared

**The rows behind each number are inside the file.** If they hold names, emails, phone numbers or anything the reader should not see, list those columns in `"hide_columns"` and build again. Tell the user this every time.

The report is one HTML file. It works offline, on phones, and prints to a clean PDF from the browser.
