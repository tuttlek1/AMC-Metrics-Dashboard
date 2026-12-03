# AMC Metrics Dashboard

A snapshot of the Appalachian Music Collective and Bristol Sessions Nights metrics dashboard
(website, email and social), rebuilt twice a day by a scheduled Claude task.

**View it:** open `index.html`, or the GitHub Pages link for this repository.

- Date choices: Last 14 days, Last 28 days, All time. The page shows when it was last updated.
- Data comes from Google Analytics 4 and Facebook/Instagram (via Windsor.ai), Brevo and Planable.
- No names or email addresses are stored; email contacts are counted by group only.

## How the update works
See [UPDATE.md](UPDATE.md). In short: `scripts/plan.py` lists the connector calls, each answer is saved
with `scripts/record.py`, and `scripts/build.py` writes `index.html` from `src/` and those answers.

## Changing the page
The page itself is `src/template.html` (the same code as the live Claude dashboard). `src/shim.js` runs it
from built-in data, and `src/overrides.js` swaps the date picker for fixed choices.
