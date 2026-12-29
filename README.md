# Report with receipts

**A free Claude skill for client reports where every number can be clicked to see the rows behind it.**

![A report with the ad spend figure open, showing the 150 rows that add up to it](media/receipt.jpg)

AI writes good reports and sometimes invents the numbers. Here, Claude writes the words and a small script works out every figure. Type a number by hand and the report refuses to build.

### [▶ Open the example report](https://aiuniqreate.github.io/report-with-receipts/skills/report-with-receipts/example/report.html)

⭐ **Star this repo** to keep it, and [**follow @aiuniqreate**](https://github.com/aiuniqreate) to get the next one.

## Install

**Claude Code, one line:**

```bash
npx skills add aiuniqreate/report-with-receipts
```

**By hand:** [download the zip](https://aiuniqreate.github.io/downloads/report-with-receipts.zip), unzip it, and put the `report-with-receipts` folder in `~/.claude/skills/`.

**You also need** Python 3.9+. There is nothing else to install.

## Use it

```
Use report-with-receipts on ads.csv. Monthly report for my client, November against October.
```

```
Check orders.csv for duplicates and total rows, then write a one-page sales summary for my manager.
```

```
Turn survey.csv into a report the client can check. No made-up numbers, and hide the email column.
```

## What happens when a number is made up

We changed one sentence in the example by hand:

```
STOPPED: 2 problem(s). No report was written.
  - summary: "412" has no receipt. Make it a fact, or add it to "allow" with the reason.
  - summary: "doubled" has no receipt. Make it a fact, or add it to "allow" with the reason.
```

## What you get

- One HTML file that opens offline, on a phone, and prints to PDF
- A receipt behind every figure: how it was worked out, which file, which rows
- A check of your data first: total rows, duplicates, two spellings of one name, text in number columns

## What is inside

- [`SKILL.md`](skills/report-with-receipts/SKILL.md): the reporting method
- [`fields.md`](skills/report-with-receipts/references/fields.md): every option
- [`receipts.py`](skills/report-with-receipts/scripts/receipts.py): one readable file, plus its [tests](skills/report-with-receipts/scripts/test_receipts.py)

## What it runs and where your data goes

Claude runs one Python script, `receipts.py`, on your computer. It reads the CSV files you name and writes one HTML report. The script sends nothing over the internet, installs nothing and keeps no copy of your data. Claude itself reads what the script prints, as in any Claude chat.

**If something goes wrong:** the script says which line to fix and writes no report until it is fixed. Still stuck? [Open an issue](https://github.com/aiuniqreate/report-with-receipts/issues).

## Good to know

- **The rows are inside the report file.** Hide columns with names or emails before you share it. The skill reminds Claude to do this.
- It proves the arithmetic. It cannot prove that your data is right or that a conclusion is fair, so read it before you send it.
- It reads CSV files. Export Excel or Sheets files as CSV first.
- The example shop is made up.
- It is an independent skill, not made or endorsed by Anthropic.

## Used it? Give credit

Post what you made and tag [@aiuniqreate](https://instagram.com/aiuniqreate). I love seeing them. Please add this line to your post or project:

```
Made with Report with receipts by AIUNIQreate: https://github.com/aiuniqreate/report-with-receipts
```

If you copy the code, the licence says you must keep the AIUNIQreate copyright notice. The AIUNIQreate name and logo are not free to use as your own.

## Licence

[MIT](LICENSE). Free for personal and paid projects.

## Made by AIUNIQreate

More free kits: [@aiuniqreate on Instagram](https://instagram.com/aiuniqreate) · [all our skills](https://github.com/aiuniqreate/skills)

Want this done for your brand, or a custom Claude skill for your team? [Start a project](https://aiuniqreate.apps.grok.bot/#brief).
