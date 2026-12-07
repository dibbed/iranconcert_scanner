# Start here: IranConcert Scanner

## Who this is for

Developers studying Playwright lifecycle and educational seat-map DOM handling.

## Three practical use cases

1. Inspect local configuration validation with synthetic values.
2. Run browser tests on a local HTML seating-map fixture.
3. Study cancellation and duplicate-action prevention without contacting ticketing services.

## First experience

Read [configuration and usage](../README.md). Run `python start.py --help`; install test dependencies and Chromium for the local browser regression tests. Automatic order submission is disabled by default. Do not exercise live booking as an installation check.

## Where it fits

The project is an educational example, not a guarantee of reservation or entitlement to seats. Respect site rules and authorized access.

## Inspectable evidence

[Offline browser regression tests](../tests/test_regressions.py).

## Feedback

[Report installation friction or a reproducible issue](https://github.com/dibbed/iranconcert_scanner/issues/new/choose). Include OS, version, minimal reproduction and expected versus actual behavior. Never include API keys, personal data or production backups.


## Verified first step (2026-12-07)

```sh
python start.py --help
```

Exited successfully in a fresh Python 3.12 environment. This verifies only CLI startup or the offline mock; it does not verify a real external service.
