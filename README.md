# Buyer Lead Verifier

A lightweight workflow for scoring buyer-intent leads, exporting ranked results to JSON, and reviewing opportunities with a human verification checklist before outreach.

## Project Structure

- `index.html` — Browser-based review queue (works on GitHub Pages or locally) with score/intent filtering, a 3-step human verification checklist, and draft pitch copy.
- `lead_scorer.py` — Python module that scores posts for buyer/hiring intent vs. service offers and matches skill keywords (Excel/CSV cleanup, PDF extraction, business research/SOPs, Python/automation).
- `feed_runner.py` — Standard-library Python script for fetching RSS/Atom or JSON feeds, deduplicating seen items, and exporting `leads.json`.

## How to Use

### 1. View the Review Page (`index.html`)
- Open `index.html` in a browser or host the repository with **GitHub Pages**.
- By default, it displays sample leads so you can test filtering and verification right away.
- Click **Load leads.json** (or place a `leads.json` file alongside `index.html` on a hosted server) to review exported leads.

### 2. Run the Python Scorer & Exporter
Place `lead_scorer.py` and `feed_runner.py` in the same folder and run:

```bash
python lead_scorer.py
python feed_runner.py
