# Alingsås Energi for Home Assistant

[![GitHub Release][releases-shield]][releases]
[![License][license-shield]][license]

A Home Assistant integration for [Alingsås Energi](https://www.alingsasenergi.se/) customers. Track electricity consumption and costs, district heating, spot prices, and waste collection pickup dates.

> **Disclaimer:** This is an unofficial integration built for personal use. It talks to Alingsås Energi's customer portal (CGI Utility Application) through a reverse-engineered API that could break at any time.
>
> Based on the [Karlstadsenergi](https://github.com/krissen/karlstadsenergi-homeassistant) integration by [@krissen](https://github.com/krissen). Both energy companies use the same CGI portal platform.

---

## Features

### Available entities

- **Waste collection sensors** -- Next pickup date for each waste type (food & residual waste, glass/metal, plastic & paper packaging)
- **Waste collection calendar** -- Calendar entities, works with HA's built-in Calendar card and [Mushroom Cards](https://github.com/piitaya/lovelace-mushroom)
- **Pickup reminders** -- Binary sensors for "pickup tomorrow" per waste type
- **Electricity consumption** -- Daily and hourly consumption data with year-over-year comparison, Energy Dashboard compatible
- **Electricity price** -- Effective energy price (SEK/kWh) derived from your invoice fee breakdown, Energy Dashboard compatible
- **Cost breakdown** -- Individual sensors for each invoice fee component: consumption fee, power fee, fixed fee, energy tax, VAT, and total cost (SEK), with monthly long-term statistics for the Energy Dashboard
- **District heating** -- Consumption, price, cost breakdown, flow and temperature difference (dT) for accounts with district heating, with long-term statistics like electricity
- **Spot price** -- Current Nord Pool SE3 spot price (hourly intervals) from fore.energy public API
- **Historical statistics** -- Hourly consumption and monthly cost data imported into HA long-term statistics with configurable depth (1--10 years, default 2). The portal API has data going back to contract start -- this integration unlocks it for Energy Dashboard graphs and history analysis.
- **Contract overview** -- Sensors for each contract (grid, trading, waste) with contract type, dates, and identifiers
- **Computed attributes** -- `days_until_pickup`, `pickup_is_today`, `pickup_is_tomorrow`
- **Session management** -- Cookie persistence across restarts and automatic re-authentication on session expiry (silent and indefinite for password logins; BankID expires after ~15 min and needs a manual re-scan -- see below). When the session expires, sensors keep their last values (marked `data_stale`) instead of going unavailable, and those values are cached on disk so they also survive a Home Assistant restart or integration reload (the re-authentication prompt still appears when action is needed). At re-authentication you can also **switch login method** -- for example move a BankID account over to customer number & password without re-adding the integration.
- **Choose what to collect** -- Switch waste collection, electricity, district heating, contracts and spot prices on or off individually (see [Choose what to collect](#choose-what-to-collect))
- **Configurable update interval** -- Set how often data is refreshed (1--24 hours)

---

## Installation

### HACS

1. Open HACS in Home Assistant.
2. Add `https://github.com/AlexNaga/ha-alingsasenergi` as a custom repository (Integration category).
3. Search for **Alingsås Energi** and click **Download**.
4. Restart Home Assistant.

### Manual

1. Copy the `custom_components/alingsasenergi` directory into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

---

## Configuration

1. Go to **Settings -> Devices & Services -> Add Integration**.
2. Search for `Alingsås Energi`.
3. Choose your authentication method (see below).
4. Choose which data to collect (see [Choose what to collect](#choose-what-to-collect)). New installations collect waste collection data only.

### Authentication methods

The integration supports two login methods. **Customer number & password is by far the best** -- it re-authenticates silently and indefinitely, with no recurring interaction. Mobile BankID is a last resort: the portal expires a BankID session after ~15 minutes and there is no way to keep it alive, so it needs frequent manual re-scans (details below).

| | Customer number & password | Mobile BankID |
|---|---|---|
| **Recommended** | **Yes** | **No** -- last resort only |
| Session lifetime | Indefinite -- silent re-login | **~15 min**, then manual QR re-scan |
| Re-auth on expiry / restart | Automatic, no interaction | Manual BankID sign-in every time |
| Setup complexity | Simple | Requires BankID app sign-in |
| Multi-account | Logs in directly | Select the account at sign-in |

#### Customer number & password (recommended)

1. Select **Kundnummer & lösenord**.
2. Enter your Alingsås Energi customer number and password.

> **Don't have a password yet?** Go to [Alingsasenergi Password Reset](https://minasidor.alingsasenergi.se/Customer/PasswordReset.aspx). Have your customer number ready (found on your invoice). Enter the customer number and a password reset link will be sent to the email address Alingsås Energi has on file for your account. Then you're good to go!

#### Mobile BankID (last resort -- not recommended)

> **Warning:** BankID is a fallback only, for users who genuinely cannot use password login. The Alingsasenergi portal expires a BankID session after **~15 minutes**, and there is **no way to keep it alive or re-authenticate automatically** -- verified by extensive testing (heartbeats, token replay, and the official app's own mechanism all expire on the same 15-minute limit). In practice, Home Assistant will prompt you to **re-scan the BankID QR roughly every ~15 minutes** of operation, which makes BankID impractical for unattended use. To soften this, sensors keep their last values (marked `data_stale`) between re-scans instead of going blank, and a re-scan acts as a refresh. **If at all possible, use customer number & password instead** (see the password-reset link above).

1. Select **Mobilt BankID**.
2. Enter your personnummer (10 or 12 digits -- a 10-digit number is expanded automatically).
3. **Scan the QR code** with the BankID app on your phone, or -- if Home Assistant is open on the same phone -- tap the **Open BankID app** link, then sign in.
4. If your personnummer is linked to multiple accounts, select which one to use.

> **On a phone:** the in-app "Open BankID app" link may not launch BankID from inside the Home Assistant Companion app (it can route back to Home Assistant). If that happens, scan the QR code from a computer, or open this page in your phone's browser. Cross-device -- Home Assistant on a computer, BankID app on your phone -- is the most reliable.

> **Already set up with BankID?** You can switch to customer number & password without removing the integration. When the re-authentication prompt appears -- or any time via **Settings -> Devices & Services -> Alingsasenergi -> Reconfigure** -- choose **Kundnummer & lösenord** and enter your customer number and password. Since password logins re-authenticate silently and indefinitely, this is the recommended way to escape the ~15-minute BankID re-scan cycle.

### Choose what to collect

Setup and **Configure** have five switches: waste collection, electricity (consumption and costs), district heating, contracts, and spot prices. New installations start with **waste collection only**, which keeps the load on the customer portal low; switch on the rest if you use it. Spot prices come from a public price API rather than the portal, but they are mainly useful together with electricity. Installations set up before this option existed keep everything switched on until you change it. At least one category must stay on.

A category that is switched off makes no requests and has no active entities. Its entities stay in Home Assistant, shown as unavailable, so that switching the category back on brings back the same entities with their history, long-term statistics and customizations. Delete them under **Settings -> Devices & Services -> Entities** only if you do not plan to switch the category on again.

District heating and contracts need account information that the portal only returns together with the electricity data. With electricity switched off, the integration still makes that one request (at the heating interval, or once a day for contracts only) but keeps only the account information. The [development documentation](docs/DEVELOPMENT.md#category-selection-and-lifecycle) has the details.

### Options

After setup, go to **Settings -> Devices & Services -> Alingsasenergi -> Configure** to adjust:

| Setting | Default | Range | Description |
|---------|---------|-------|-------------|
| Data to collect | Waste collection only (new installations) | Any combination, at least one | Which categories to fetch; see [Choose what to collect](#choose-what-to-collect) |
| Update interval | 6 hours | 1--24 hours | How often to fetch new data |
| Statistics history | 2 years | 1--10 years | How far back to import hourly consumption and monthly cost data |

> **Tip:** Waste pickup dates rarely change, so 6--12 hours is usually sufficient. Electricity and district heating update more often (1/6 of the waste interval, minimum 1 hour); contracts update daily and spot prices every 15 minutes. The history setting applies to electricity and district heating and controls the initial backfill depth -- the first refresh fetches the full historical range, and subsequent refreshes use a shorter window while still importing any new data points.

> **Note:** Waste collection may work differently or not at all for Alingsås Energi -- the code is kept but untested.

---

## Entities and automations

See **[Entities](docs/user/entities.md)** for a reference of all sensors, calendars, binary sensors, and their attributes, with automation examples.

---

## Dashboard examples

See **[Dashboard examples](docs/user/dashboard-examples.md)** for card configurations using Mushroom Cards, Custom Button Card, and the built-in Calendar card.

---

## Advanced usage

See **[Advanced usage](docs/user/advanced.md)** for service calls, manual data refresh, template sensors (pickup countdown, cost estimates, price level), spot price automations, and smart plug control.

---

## Troubleshooting

See the **[Troubleshooting guide](docs/user/troubleshooting.md)** for solutions to common issues (sensors unavailable, missing data, authentication problems, Energy Dashboard setup).

---

## Known limitations

### Electricity consumption data lag

The portal API provides historical consumption data only. Depending on your meter and billing cycle, data may lag days or weeks behind real-time. The `latest_date` attribute on the electricity consumption sensor shows the actual date of the most recent data point -- use this to judge how current the data is.

### Electricity consumption and Energy Dashboard

The consumption sensor is informational only (no `state_class`) because the portal API provides delayed historical data, not real-time metering. For the Energy Dashboard, use the external statistic `alingsasenergi:electricity_consumption_<customer_id>`, which is imported with correct hourly timestamps. See the [Troubleshooting guide](docs/user/troubleshooting.md#energy-dashboard-shows-incorrect-consumption-or-cost-values) for details on choosing the right statistic.

### Orphaned entity registry entries

Two situations can leave a waste entity showing as "unavailable" in the entity registry:

- **A service was renamed before v0.5.0.** Earlier versions identified waste entities by the service *name*, so when Alingsasenergi renamed a collection service (for example "Glas/Metall" -> "Glas- och metallförpackningar") the old entity was orphaned and a new one created. As of v0.5.0 entities are keyed on a stable service id and renames are handled transparently -- existing entities are migrated automatically on update -- but a service renamed *before* you updated leaves one stale entry per waste line.
- **The entity mode changed.** The integration creates waste entities in one of two modes -- detailed (one entity per service line) or summary (one entity per waste type) -- depending on what data the API returns at startup. If the mode changes between restarts (for example, the detailed Flex API becomes available after initially being unreachable), both sets of entities may appear and the old set shows as "unavailable".

To remove stale entries: go to **Settings -> Devices & Services -> Entities**, filter by "unavailable", and delete them manually.

### Personnummer in API URLs

The upstream Alingsasenergi portal API requires the personnummer in URL paths when authenticating via BankID. All communication with the portal uses HTTPS, so the URL path (including the personnummer) is encrypted in transit. This is an upstream API design decision that this integration cannot change.

---

## Development

See **[Development documentation](docs/DEVELOPMENT.md)** for architecture details, API notes, and how to set up a development environment.

---

## Data source

All data is retrieved from the [Alingsås Energi customer portal](https://minasidor.alingsasenergi.se). This integration is not affiliated with or endorsed by Alingsås Energi AB.

Spot prices are fetched from the [fore.energy](https://fore.energy) public API (SE3 area).

---

## Credits

Based on the [Karlstadsenergi](https://github.com/krissen/karlstadsenergi-homeassistant) integration by [@krissen](https://github.com/krissen).

**Maintainer:** [@AlexNaga](https://github.com/AlexNaga)

---

[license-shield]: https://img.shields.io/github/license/AlexNaga/ha-alingsasenergi.svg?style=for-the-badge
[license]: https://github.com/AlexNaga/ha-alingsasenergi/blob/main/LICENSE
[releases-shield]: https://img.shields.io/github/release/AlexNaga/ha-alingsasenergi.svg?style=for-the-badge
[releases]: https://github.com/AlexNaga/ha-alingsasenergi/releases
