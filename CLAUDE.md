# sight-website – rules for Claude

## Trailhead
- **What exists:** one page, `index.html` (Portuguese, English at `?lang=en`), images in `img/`. How it is deployed: vault note `02 Product/Website and brand/SIGHT website (live).md`.
- **Run / test:** `python3 -m http.server` in the repo, open both languages; no automated tests.
- **Merge yes:** Lucas (Sharp owns the site, D-043: tell him about text changes). Default branch is `master`.
- **Read first:** past mistakes are in `01 Company/Lessons/Lessons - sight-website.md` (Sight shared drive). Add one line there after a PR review or failed session.
- **Guards are enforced, not advice:** `.claude/settings.json` + `.claude/hooks/` block pushes to main/master, force-pushes, `gh pr merge`, secrets in commits, secrets-file reads and writes to client systems (D-140). If one blocks you, change the command (branch + PR); never work around it. See `.claude/README.md`.

Sight's public website: one page, plain HTML (`index.html`, images in `img/`), Portuguese by default with English at `?lang=en`. Owner: Sharp (D-043). Description, hosting and open flags: vault note `02 Product/Website and brand/SIGHT website (live).md`. Check there how the site is deployed before changing anything that goes live.

## What may be on the site
- **Say only true things (D-256).** Every claim and number needs a source in the vault; if there is none, leave it out.
- **No Gerar or Grupo Gera material without a logged decision.** No plant names, plant specs, inspection results, portfolio figures, photos, IR or drone images, or logos (NDA clauses 1.2 and 4.4.2(b), D-013), until the Gerar-material decision is in the Decision Log and Gerar's written OK exists.
- Ona screens only as real renders, with synthetic data labelled on screen (D-291).
- Never put secrets, keys or personal emails other than the agreed contact address in the page.

## How we work
- Before any commit, push or PR: add the change to the "Sight PR review" sheet ("Other repos" tab, IDs `WEB-…`) and wait for Lucas's OK on that row. Sharp owns the site (D-043): tell him about any text change.
- Work on a branch (`lucas/<task>`) and open a PR against `master`. Never push to `master` directly.
- Open `index.html` locally (or `python3 -m http.server`) and check both languages before saying it works.
- Words come from the Sight Glossary (vault, `03 Data and taxonomy`): product, issue (ocorrência), Chat, "Sight" in prose (D-104, D-106, D-108). Colours: Night & Sunrise (vault, `SIGHT Color System`).
- After a PR review or a failed session, add one line to `01 Company/Lessons/Lessons - sight-website.md` in the vault.
