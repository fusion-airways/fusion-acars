# Isolated human round trip

Use the private test environment in [Installation](INSTALLATION.md). The
developer wrapper creates a network namespace with loopback only. Run a
browser in the same namespace or use the automated checks below. On other
hosts provide equivalent network isolation and a separate virtual environment.
Keep this runtime apart from clean installation tests, PAC, staging and any
operator data. The example contains no assigned airline designators.

## Recreate the synthetic dataset

From the repository in the isolated shell, run the following once for a new
**demo**. Keep the printed directory private. The administrator password is
chosen at the terminal. No shared credentials or external logins are used.

```bash
umask 077
export PAC_PROFILE=fusion PAC_STAGING=1 PAC_PUBLIC=0 PAC_HOST=127.0.0.1 PAC_PORT=5050
export PAC_DATA_DIR="$(mktemp -d /root/development/runtime/fusion-acars/demo.XXXXXXXX)"
printf '%s\n' "$PAC_DATA_DIR"
cp docs/fusion/examples/airline.json "$PAC_DATA_DIR/airline.json"
python -m flask --app app init-admin --pilot-id DEV01 --name "Demo Administrator"
python -m flask --app app init-round-trip --pilot-id DEV01
python app.py
```

`init-round-trip` explicitly selects an active, checked or waived pilot with
no station or at KIAD. It sets KIAD if necessary. Default date is tomorrow
in Washington. Supply `--date YYYY-MM-DD` inside both publication windows
to pin a date. Repeating with the same date creates nothing. A different
date or existing unrelated operational dataset requires a fresh demo
directory. To restart, preserve profile, directory and airline file and run
`python app.py` again. Never run the demo command on the owner's installation.

The registration, users, service numbers and times below are **synthetic**.
Both airports already exist in the reference catalog. No routes or airport
data are imported. Both flights share one active LAB group with a B738P
aircraft registered TEST-738. Each operates on the selected local date only.

Service | Flight | Local departure | Local arrival | Block time
---|---|---|---|---:
LAB-OUT | DEV201 | KIAD 08:00 America/New_York | KORD 09:15 America/Chicago | 135 min
LAB-BACK | DEV202 | KORD 11:00 America/Chicago | KIAD 14:00 America/New_York | 120 min

## Reproduce the evidence

In a disposable source export using the isolated environment, run these
commands. They create separate temporary stores and can run independently of
the interactive demo. The browser command accepts an optional screenshot path.

```bash
python -m pytest -q -s -p no:cacheprovider tests/test_scheduled.py
python tools/check_schedule.py --output "$PAC_DATA_DIR/screens"
python tools/check_fusion.py
```

- The staff API fixtures activate the variant, enter an example profile,
  create the group, add aircraft, save services and publish. The CLI fixture
  calls the same operations twice. The browser logs in, inspects the fleet,
  edits DEV201, republishes, filters flights, claims the outbound, signs,
  releases, then delays and cancels that occurrence. Review the history.
- The recording test uses ordinary TEST1 and TEST2 pilot sessions and a
  separate ADMIN. TEST1 holds DEV201. TEST2 fails to obtain the same leg.
  Repeat after a process restart, release twice, rebook and fly. The in-memory
  fixture builds a FlightRecorder export with synthetic OOOI times, landing,
  fuel and destination telemetry. It submits through the existing ACARS
  completion and PIREP endpoints. Return with the same asset from KORD.
- Expect two PIREPs, two completed legs, one available aircraft at KIAD, two
  cycles and 200 airborne minutes (105 + 95). No wallet, cargo or ticket
  settlement. Restart with history and run SQLite integrity checks. The
  recorder timestamps are compressed test inputs. They do not prove elapsed
  schedule adherence, a live flight, flight model accuracy or addon support.
- Additional cases use two synchronized clients, multiple legs or aircraft,
  post-booking grounding, a registration change, autumn and spring DST cases,
  a stale release request, a fresh process accepting live updates and an
  injected SQLite connection loss. The interrupted request deliberately logs
  a server exception. The transaction must roll back and the other pilot can
  immediately reserve the same aircraft.
- Review the clean installation separately. It must still show an empty
  flight board and no operational inventory. Use [owner acceptance
  checks](PHASE_2_IMPLEMENTATION.md) before considering staging or live tests.
