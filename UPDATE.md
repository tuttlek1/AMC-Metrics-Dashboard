# Updating the dashboard snapshot

Run from the repository folder. Connectors needed: **Windsor.ai** (signed in as the ETSU account),
**Brevo** and **Planable**. Nothing here sends, posts or changes anything in those tools, except
asking Planable to refresh its post stats.

## 1. Plan the calls

```
python3 scripts/plan.py
```

This clears `data/raw/`, writes `data/plan.json` and prints every call: an `id`, the `connector`,
the `tool` and the exact `args`. Use the args exactly as printed.

## 2. Make each call and save its answer

- Do `planable_refresh` first. It has nothing to record.
- For every other call, make it, wait for the finished answer (Windsor.ai calls often run in the
  background and arrive later as a notification), then save it:
  - If the answer was saved to a file because it was large:  
    `python3 scripts/record.py <id> <that-file>`
  - Otherwise, pass the answer text on standard input:  
    `python3 scripts/record.py <id> - <<'EOF'` … the answer … `EOF`
- To keep long answers short you may: leave out Windsor.ai rows whose numbers are all zero; drop
  Brevo's `statsByDevice` / `statsByBrowser` blocks from campaign lists; shorten Planable
  `textPreview` captions to about 160 characters. Never change any number, id, date or link.
- Planable `get_post_metrics`: if `hasMore` is true, call again with `offset` 100, 200, … and record
  as `planable_posts@all#100`, `bsn_posts@all#100`, and so on.
- Brevo `contacts_get_contacts`: `record.py` removes names and email addresses automatically. If the
  count is over 1000, call again with `offset` 1000 and record as `brevo_contacts#1000`.
- If a call fails, try it once more. A Windsor.ai answer that says `pending` is not finished: wait.

## 3. Email device reports

```
python3 scripts/plan.py devices
```

This prints one Brevo `email_campaign_management_get_email_campaign` call per campaign. Make each and
record it under its id (`brevo_device@<campaign id>`).

## 4. Build and check

```
python3 scripts/build.py
```

It stops and names anything missing. If something is still missing after a retry, **do not publish**:
leave the current `index.html` in place and report which source failed.

## 5. Publish

```
git add index.html
git commit -m "Update dashboard data"
git push
```

Never commit `data/` (it's ignored).
