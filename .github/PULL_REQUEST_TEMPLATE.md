## Summary
- What changed and why?

## Verification Checklist
- [ ] `uv run ruff check .` passes
- [ ] `uv run mypy --strict src tests` passes
- [ ] `uv run bandit -r src -q` reports 0 issues
- [ ] `uv run pytest -q` passes (including `test_locale_packs.py` if editing `locales/`)
- [ ] Zero browser-cookie reading, zero hardcoded secrets, and zero proprietary coupling (`MIOU-Safe-v1`)
