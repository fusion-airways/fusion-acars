# Airline configuration

Use [the public example](examples/airline.json) in a new private runtime
directory. See [installation](INSTALLATION.md) for the exact startup procedure.
The file contains **public identity only**. The server encodes it into the
web page. Never put tokens, passwords, personal addresses, integration settings
or paths to private files here. Every field is required. Use the empty string
where the table permits it. Unknown keys, surrounding whitespace, non-printing
values and invalid types stop startup. Restart after editing.

| JSON field | Example | Meaning and validation |
|---|---|---|
| `profile` | `fusion` | Independent initialization, literal value. |
| `identifier` | `fusion-dev` | Development installation key, 2–40 lowercase letters, digits, underscore or hyphen, first character alphanumeric. Also scopes the web session cookie. |
| `name` | Fusion Airways | Display name, 1–80 characters. |
| `short_name` | Fusion | Short label, 1–28 characters. |
| `title` | Fusion Airways · Flight Operations | Browser title, 1–100 characters. |
| `icao` | empty | Unassigned, blank or three uppercase letters. Never derive filing authority from a flight prefix. |
| `iata` | empty | Unassigned, blank or two uppercase alphanumeric characters. |
| `callsign` | empty | Unassigned, up to 32 uppercase letters, digits, spaces or hyphens. |
| `flight_prefix` | `DEV` | Two to five uppercase letters. Development flight display and inherited generated pilot number prefix. The first administrator supplies an independent ID. |
| `currency` | `USD` | Three uppercase letters. Development accounting label, no conversion or exchange-rate logic. |
| `opening_balance` | `0` | Whole units, integer 0 through 10¹² inclusive. Starting cash, no ledger credit. |
| `acars_company` | Fusion Operations | Local company label for communications and sender identity, 1–48 characters. No network station assignment. |
| `contact` | `operations@example.invalid` | Empty or a public address matching the simple email pattern in `airline.load`. No mail account is provisioned. |
| `logo` | empty | Optional local `/static/` path ending in lowercase png, jpg, webp or svg. Empty uses text. |
| `icon` | empty | Optional local `/static/` path ending in lowercase png, ico or svg. Empty omits the custom icon. |

Names, title and company label exclude angle brackets. Local asset paths
permit letters, numbers, underscore, hyphen and slash before the extension.
Supply reviewed, rights-cleared static files first. The loader checks path
format only. No official airline codes, callsign, logo, capital, currency,
pilot numbering policy or contact address have been assigned by this example.
Review **all** example values before establishing persistent data.

## Selection and persistence

| Inputs at startup | Behavior |
|---|---|
| No file, profile omitted or `pac` | Existing PAC path, including legacy first-run seeds on a blank database. Use only for compatibility. |
| `PAC_PROFILE=fusion` and no file | Stop before initialization. Use this explicit setting for Fusion. |
| File plus dedicated `PAC_DATA_DIR`, profile omitted or `fusion` | Validate, then create or verify the installation marker under the SQLite writer lock. |
| File plus `pac`, unknown profile or repository data directory | Reject the mismatch. |
| Existing unmarked database with tables plus Fusion file | Reject without conversion. |
| Marked logbook with missing or mismatched file | Reject. Restore matching configuration and database together. |

The marker records identifier, currency, opening amount and the ID used for
initial provisioning. The first three cannot be changed through a seed
profile. Changing a name or logo leaves records intact. Never create a new
logbook as a workaround for a mismatch. Investigate and restore the correct
pair from a verified backup. One process serves one operator. Hot profile
switching and shared directories are unsupported.

`app.settings` applies installation defaults over inherited settings. Airline
identity and opening terms come from the file. Existing site copy and pilot
preferences have separate storage. Avoid assigning tokens or enabling services
in inherited settings panels. External sends, external feed reads and mission
generation remain disabled for this profile. Credentials alone cannot activate
them. A future activation policy requires owner review, dedicated accounts,
verified destinations and independent tests. Commercial housekeeping is
paused even after manual fleet changes. The current profile is for setup
and offline evaluation.
