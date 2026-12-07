# Local validation, 2026-12-07

- Real local Chromium against controlled HTML fixtures: malformed/duplicate layout and ambiguous identifiers fail closed. Existing tests also cover cancellation and HTTP/network failure paths using mocks.
- Reproduce with `TEST_BROWSER=1 python -m pytest -q` on Linux, or set TEST_BROWSER=1 in the Windows environment.
- No live ticket site, actual reservation, payment, or current-site DOM compatibility validation was performed.

Results are local observations, not production guarantees or published CI runs.

Final local pytest: 23 passed with TEST_BROWSER=1.
