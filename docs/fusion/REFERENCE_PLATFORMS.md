# Reference platforms and source register

Assessment for owner review, 14 December 2026. These are sources for requirements.
PAC-ACARS remains the operational foundation for Fusion.
See the [comparison](FEATURE_COMPARISON.md) and [proposed model](PASSENGER_OPERATIONS_CONCEPT.md).

## Evidence and license boundaries

The links pin the exact source trees examined. The v7 release tag was selected
explicitly. The module versions come from `module.json` and the theme version
from the layout's `theme_version.blade.php`. Module revisions are snapshots
of their default branches. Their documentation specifies a v7 minimum of
7.0.10. This supports screening against 7.0.13, without runtime verification.

| Key and source | Version and inspected commit | License evidence and constraints |
|---|---|---|
| V · [phpVMS](https://github.com/phpvms/phpvms/tree/057a06b97e781460c5418a40dd6f8bc02f609b5d) | [7.0.13](https://github.com/phpvms/phpvms/releases/tag/7.0.13) · `057a06b97e781460c5418a40dd6f8bc02f609b5d` | [BSD 3-Clause](https://github.com/phpvms/phpvms/blob/057a06b97e781460c5418a40dd6f8bc02f609b5d/LICENSE). Preserve notices, conditions and disclaimer in source or accompanying binary material. No implied endorsement. |
| B · [DisposableBasic](https://github.com/FatihKoz/DisposableBasic/tree/3e1447c79a41dd5292918c73386001ca7c26d813) | 3.7.7 · `3e1447c79a41dd5292918c73386001ca7c26d813` | [Custom restricted terms](https://github.com/FatihKoz/DisposableBasic/blob/3e1447c79a41dd5292918c73386001ca7c26d813/LICENSE), common conditions below. |
| S · [DisposableSpecial](https://github.com/FatihKoz/DisposableSpecial/tree/01aab64eea4b2fce7fb407b237b5b8adbcd4c075) | Extended Pack 3.7.12 · `01aab64eea4b2fce7fb407b237b5b8adbcd4c075` | [Additional restrictions](https://github.com/FatihKoz/DisposableSpecial/blob/01aab64eea4b2fce7fb407b237b5b8adbcd4c075/LICENSE). Written permission for redistribution, with a narrowly worded third-party theme provision concerning Blade views. Assume no reuse. |
| T · [DisposableTheme](https://github.com/FatihKoz/DisposableTheme/tree/77e9dcb30a4b5c7fe36da0222cf80eedc50e1158) | v3, layout reports 3.7.0 · `77e9dcb30a4b5c7fe36da0222cf80eedc50e1158` | [Custom restricted terms](https://github.com/FatihKoz/DisposableTheme/blob/77e9dcb30a4b5c7fe36da0222cf80eedc50e1158/LICENSE), common conditions below. |
| A · [DisposableAirports](https://github.com/FatihKoz/DisposableAirports/tree/b274e8e3237e3af844bb6a57f4cbf7d5f3e80afd) | 1.0.9 · `b274e8e3237e3af844bb6a57f4cbf7d5f3e80afd` | [Custom restricted terms](https://github.com/FatihKoz/DisposableAirports/blob/b274e8e3237e3af844bb6a57f4cbf7d5f3e80afd/LICENSE), common conditions below. |

All four Disposable notices require credit, retention of notices and
disclaimers, and restrict endorsement. They require visible linked footer
credit unless waived in writing for the domain, and bar specified operators
and derivatives. The Basic, Airports and Theme license files matched byte for
byte. Special has separate provisions. Public visibility grants no blanket
redistribution permission. No decision on third-party asset rights or legal
clearance is implied. Any proposed reuse requires separate owner approval
and a specific license review, including bundled assets, data and dependencies.
Preserve Joseph Pagani's attribution and the inherited repository's terms.
No PHP port, theme copy, external dependencies or redistributed reference files.

## Method and source keys used in the matrix

Read-only source archives are outside the checkout in
`/root/development/references/fusion-phase1/`. No application, installer,
migration, package manager or live airline site was run against those sources.
The [v7 documentation](https://docs.phpvms.net/docs/v7) supplies orientation.
The pinned tree takes precedence over current docs, changelogs and v8.
The following paths are relative to the linked snapshots. Controller names
under V refer to `app/Http/Controllers`, services to `app/Services` and
models to `app/Models`.

| Key | Sources inspected and scope |
|---|---|
| VF | V Aircraft, Subfleet, Typerating, SimBriefAircraft and SimBriefAirframe models, FleetService, Admin Aircraft and Subfleet controllers. Attributes, associations, rank gates. |
| VL | V Frontend/SimBriefController.php, SimBriefService, Fare and PirepFare models. Load factors, mass components, saved counts. |
| VR | V FareService, Admin/FareController.php, Flight and Subfleet fare relations. Base price, cost, capacity, overrides and reconciliation. |
| VS | V Flight, Airport, Bid and Acars models, BidService, FlightService, ImportExport/FlightImporter.php. Day mask, effective interval, route legs, eligibility and bid lifecycle. |
| VE | V Finance/PirepFinanceService.php, RecurringFinanceService.php in that directory, FinanceService, Expense, Journal and Admin Finance controller. Event hooks, fares, fuel, handling, pilot pay, postings. |
| VP | V User, Rank, Award, News, Role, Permission, Pirep and Event models, corresponding admin controllers, ImportService, ExportService and `app/Notifications/Messages/Broadcast/PirepFiled.php`. |
| VT | V `resources/views/layouts/beta/` flights, dashboard, livemap, airports, pireps and Admin controller index. |
| B | Basic README features, Models/DB_Spec.php and DB_Tech.php, Services/DB_FleetServices.php, DB_FlightServices.php, DB_StatServices.php and PIREP listeners. |
| S | Special README maintenance, expenses, income and assignments, Models/DS_Maintenance.php, DS_Assignment.php, DS_Notam.php, DS_Tour.php, Services/DS_MaintenanceServices.php and Listeners/Gen_Maintenance.php. |
| SE | Special Listeners/Expense_Airport.php, Expense_Enroute.php, Expense_Fuel.php, Expense_Maintenance.php and Fare_InFlight.php. |
| T | Theme `docs/README.md` and `resources/views/layouts/Disposable_v3/`, especially flights/search, table, bids, SimBrief form and briefing partials, dashboard and navigation. |
| A | Airports README, Services/DA_AirportServices.php and Listeners/Gen_Cron.php. |

Screening the author's public Disposable repositories identified Airports as
the additional relevant v7 module. Its schedule and PIREP coverage checks
suggest a useful import validation report. Automatic pruning would risk
removing alternates or airports needed for diversions and historic records.
Retain PAC's local airport catalog. Review provenance before refreshing it.
No other relevant public v7 module was established in this search.

The Fusion fare and MEL modules were unavailable. Only their owner-described
purposes are known. No finding here establishes their fields, logic, license,
API, compatibility or feature coverage. Ask for authorized snapshots and
synthetic decision examples before designing either interface. No existing
Fusion phpVMS installation was accessed. Static analysis can establish visible
relationships and intent. It cannot establish production behavior, race
safety, deployment compatibility, realism, or the absence of features in
other releases or private modules.
