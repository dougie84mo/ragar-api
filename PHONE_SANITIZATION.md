# Phone Number Database Sanitization

## Overview
This script cleans existing phone numbers in the database by removing all non-digit characters and formatting them properly.

## What it does:
- ✅ Removes all alphabetical characters from phone numbers
- ✅ Removes special characters except digits
- ✅ Formats 11-digit numbers starting with 1 as: `1-(###)-###-####`
- ✅ Formats 10-digit numbers as: `1-(###)-###-####` (adds country code 1)
- ✅ Keeps other digit-only numbers as-is
- ✅ Clears empty/invalid phone numbers

## How to run:

### Option 1: Using Docker (recommended for your setup)
```bash
cd /srv
docker compose exec api python scripts/run_sanitization.py
```

### Option 2: If API container is not running, start it first
```bash
cd /srv
docker compose up -d api
docker compose exec api python scripts/run_sanitization.py
```

### Option 3: Run as one-off container
```bash
cd /srv
docker compose run --rm api python scripts/run_sanitization.py
```

## Example transformations:
- `"abc123def456ghi7890"` → `"1-(234)-567-890"`
- `"(555) 123-4567"` → `"1-(555)-123-4567"`
- `"1-555-123-4567"` → `"1-(555)-123-4567"`
- `"18106983198"` → `"1-(810)-698-3198"`
- `"555.123.4567"` → `"1-(555)-123-4567"`

## Safety:
- ✅ Non-destructive: Only updates invalid formats
- ✅ Preserves valid phone numbers
- ✅ Shows what changes are being made
- ✅ Can be run multiple times safely

## After running:
All phone numbers in the database will be in the correct `1-(###)-###-####` format and contain only digits with proper formatting.
