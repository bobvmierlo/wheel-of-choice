# 🎡 Wheel of Choice — shared decision wheels

A tiny webapp that settles "where to next?" — and "where do we eat?" —
with a wheel-of-fortune spin. A small Flask server stores accounts and
wheels; the frontend is plain HTML/CSS/JS with no build step.

## Screenshots

A seeded holidays wheel, a spin result, customising the entries, and the
admin panel — see the [`screenshots/`](screenshots/) folder for these
full-size.

| | |
|:---:|:---:|
| ![A seeded holidays wheel with trip-preference filters](screenshots/wheel.png) | ![A spin result showing the picked destination](screenshots/result.png) |
| **The wheel** — filters, flags and favourites | **A spin result** — tags, notes and planning links |
| ![Managing and customising the wheel's entries](screenshots/manage.png) | ![The admin panel with registration controls](screenshots/admin.png) |
| **Manage the wheel** — add & tag your own | **Admin** — accounts, registration & invites |

## Features

- **Accounts** 👤 — registering takes ten seconds: a name, a password
  and (optionally) an e-mail address. Log in with either your name or your
  e-mail. Your wheels, favourites and filter preferences are saved to your
  account; the 🔑 button manages your e-mail, password and sign-on link.
- **Single sign-on** 🔐 (optional) — log in through an OpenID Connect
  provider such as **Authentik**, next to (not instead of) passwords.
  Existing accounts are matched by e-mail address on their first
  sign-on. See [Single sign-on](#-single-sign-on-optional) below.
- **Wheels, plural** 🎡 — every wheel is its own little world: its own
  entries, its own spin history, its own share code. A user can hold any
  number of wheels (shown as tabs; ➕ creates or joins another one), and
  a wheel can be shared with any number of accounts. There are three
  kinds:
  - 🌍 **Holidays** — countries and larger regions, seeded from the
    catalogue via a few onboarding questions.
  - 🏙️ **City trips** — cities in and around Europe, seeded the same way.
  - 🍽️ **Restaurants** — a fully custom list: no seeding, you add every
    spot yourself, and **no vetoes** — where the wheel lands is where
    you eat.
    ✨ **Suggestions** set a postcode per wheel and show well-rated
    places nearby from the MICHELIN Guide and Gault&Millau, food-blog
    news, and your own exceptions — see
    [Restaurant suggestions](#-restaurant-suggestions).
  - 🎯 **Anything else** — a blank wheel for whatever you can't decide
    on: films, board games, who does the dishes. Like a restaurant
    wheel, minus the location and the date polls.
- **Onboarding per travel wheel** 🧭 — creating a holidays or city-trips
  wheel asks a few quick questions (where's home, how far you'll roam,
  what you love on a trip, budget style, and which places you're already
  dreaming of) and seeds that wheel with destinations that make sense
  for you: distances are computed relative to *your* home region,
  far-away places are parked as disabled instead of cluttering the
  wheel, and local gems get switched on for the homes they're near — a
  Benelux wheel starts with Maastricht and Lille on it, a British one
  with York and Galway. The best vibe/budget matches are pre-starred as
  favourites, and the places you picked yourself start starred too —
  even when they're beyond your roam range.
- **Per-wheel sharing** 🔗 — every wheel has its **own** share code and
  invite link; a code joins exactly that one wheel and nothing else. So
  you can share your restaurant wheel with the whole friend group while
  the holiday wheel stays between the two of you — and one person can be
  on their partner's holiday wheel, their family's city-trip wheel and
  three restaurant wheels at once. Everyone on a wheel spins the *same*
  wheel: entries, favourites and history stay in sync, while everyone
  keeps their own filters. Right after joining, a welcome screen invites
  the newcomer to star the entries *they* dream of.
- **Share to people directly** 👥 — no need to pass a code around when
  the person already has an account: the share screen lets you pick one
  or more existing users from a list and send them the wheel. Each gets
  a push notification and a banner at the top of the app to **Accept** or
  **Dismiss** — the wheel only lands on their list once they accept, and
  the sharer sees who's still "waiting to accept". The share-code and
  invite-link routes stay exactly as they were.
- **Spin the wheel** 🎡 — filled with every entry that matches your
  current preferences.
- **Trip preferences** (travel wheels) that filter what lands on the
  wheel — every group is multi-select (pick e.g. both *low* and *mid*
  budget; *Any* clears the group):
  - 💶 **Budget**: low / mid / high
  - ✈️ **Distance**: regional (car/train), Europe, or long-haul
  - 👥 **Travel party**: just the two of you, or with friends & family
  - 🌲 **Vibe**: nature, culture & museums, food, beach, nightlife,
    adventure, wellness, or snow
  - 📅 **Season**: when you want to travel (destinations are tagged with
    their best months)
- **Favourites** ⭐ — every star is personal: star the entries you love
  (in the manage panel, during creation, or on the joiner's welcome
  screen) and they get a double-width segment on the wheel. Every extra
  star from another member widens the slice further 🌟 (up to four
  wide) — the wheel leans toward what you agree on.
- **Manage the wheel** ⚙️ — untick entries to keep them off the wheel,
  ✏️ edit any entry's name and tags, delete them, or add your own. On a
  restaurant wheel the form is a name, an emoji, a **location**, notes and
  links. If the server has a Google Maps key configured, the location
  field can **search for the exact place** by name or address and pin it,
  so its precise address drops straight into the calendar invite when a
  date is locked — see [Restaurant location
  search](#-restaurant-location-search-optional). Without a key it stays a
  plain address field (and the 🔍 button just opens a Maps search).
  Restaurant and custom entries can carry **tags** (*pizza*, *takeaway*,
  *2 players*); pick tags in the side panel to only spin those — each
  member keeps their own tag filter. **📋 Add several at once** takes a
  pasted list, one per line (a leading emoji becomes the icon). A name
  that's already on the wheel isn't added twice. Deleting an entry shows
  an **↩️ Undo** for a few seconds. And **⬇️ Download this wheel** saves
  its entries and history as JSON — no admin needed.
- **Wheel settings** 🔗 — in the share screen any member can **rename**
  the wheel, **swap in a new share code** (the old code and invite link
  stop working at once), see who's on it and **take someone off** (or
  withdraw an invitation that's still waiting), and move the wheel's
  tab left or right.
- **Veto & respin** 🙅 (travel wheels) — every member gets exactly one
  veto per round (tracked on the server, so no sneaky double vetoes),
  and a spin one member accepts waits for the others' thumbs-up: their
  devices show the pick with an accept-or-veto banner, and with three or
  four members it only counts once *everyone* who can still veto has
  okayed it. A round closes when a pick makes it into the history.
  While a pick waits, nobody else can spin over it, and the spinner can
  **↩️ take it back**. If the last person it waits for drops out some
  other way — vetoes something else, leaves, or is taken off the wheel —
  the pick counts as accepted instead of waiting forever. Other members'
  devices pick up every change (new entries, stars, edits) within a few
  seconds.
  Restaurant and custom wheels skip all of this: the wheel's word is final and the
  pick goes straight into the history.
- **Spin history & trip status** 📖 — accepted picks are saved
  (including who spun them) so you can look back. On travel wheels each
  pick can be marked 📅 *Booked* or ✅ *Been there* (with optional trip
  dates) from its info view; marking a pick "been there" takes the
  destination off the wheel automatically, so you don't spin Rome again
  next year — un-mark it and it's back on. A single pick can be removed
  with its ✕ (with undo), and the history — up to 500 picks — can be
  downloaded as a **CSV** spreadsheet or a **calendar** (.ics) of every
  dated pick.
- **Entry info & links** 📍 — every entry can carry notes and links.
  Click a pick in the spin history (or a name in the manage panel) to
  see its tags, your notes, and clickable links (seeded destinations
  start with their Wikivoyage and Wikipedia pages), plus ready-made
  planning searches — ✈️ flights and 🛏️ stays for travel wheels, 📍 a
  maps lookup for restaurants; the spin result shows the notes and links
  too, so you can start planning right away.
- **Date polls** 🗳️ (restaurant and travel wheels) — once the wheel
  picks *where*, settle *when*: open the pick and start a Doodle-style
  poll, everyone ticks the evenings they can make, and any evening you
  all agree on locks in with a tap. On a travel wheel you put up start
  dates for a trip of so many nights (up to a year ahead); the locked
  one fills in the pick's trip dates (then drops into your calendar as an .ics or
  Google link). Optionally link your own calendar by its secret iCal
  address — no Google account or app needed — and the date grid marks
  the evenings you're already busy, just for you. Setup in
  [Date polls & calendars](#️-date-polls--calendars-restaurant-wheels).
- **Push notifications** 🔔 — optional, per device: get a ping when
  someone spins and waits for your thumbs-up, when a pick gets vetoed,
  when the decision is final, and when a member adds a new entry to a
  shared wheel — even with the app closed. Standard
  Web Push straight from your own server (no Firebase, no accounts with
  anyone); works on Android and, as a Home-Screen app, on iOS 16.4+.
  Setup in [Push notifications](#-push-notifications-optional).
- **Your language** 🌐 — English and Dutch out of the box, picked from
  your browser (or the menu top-left). Every other language is one
  translation file away — see [Translations](#-translations).
- **Logged-in devices** 📍 — see where you're logged in, log a device
  out, or all others at once; changing your password logs the other
  devices out.
- **Installable** 📲 — the app is a PWA: add it to your phone's home
  screen and it opens full-screen with its own icon, like an app-store
  app — without the app store.
- **Admin** 🛠️ — the first account ever registered runs the place: it can
  make other users admin, pull someone out of every wheel they share,
  reset a locked-out user's password, set an account's e-mail address,
  unlink single sign-on, delete accounts, download or
  restore a full backup of the database, and trigger a server self-update
  (see below). It also controls **who can sign up**: leave registration
  **open** (anyone can create an account) or switch it to **invite-only**
  for an internet-facing server — then hand out single-use **invite
  links**, one per person, from the admin panel. (Wheel invite links keep
  working regardless: sharing a wheel always lets the newcomer sign up.)

**Storage**: everything lives on the server in one SQLite database,
`data/wheel-of-choice.sqlite3` — accounts (passwords stored as scrypt
hashes), login sessions (only a hash of each token is stored; they
expire after 90 days), push subscriptions, and every wheel. Only your
login token stays in the browser. Next to it sits
`vapid-private-key.pem`, the key that signs push notifications, and
`backups/` with the [daily automatic backups](#-backup--restore). See
[Backup & restore](#-backup--restore) for moving all of it in one go.
Older versions kept everything in `data/db.json`: it's imported into
SQLite on the first start and kept as `db.json.imported`.
Older databases are migrated automatically: the shared *spaces* of v2
are split into independent wheels (the old space code keeps working — it
now joins the holidays wheel, and the city-trips wheel gets a fresh code
of its own), and the pre-account layout becomes unclaimed wheels the
first account can adopt from the first-wheel screen.

## Running locally

```bash
pip install -r requirements.txt   # or: apt install python3-flask python3-waitress
python3 server.py
# then open http://localhost:8000
```

`server.py` serves the app with [waitress](https://docs.pylonsproject.org/projects/waitress/),
a production-grade Python web server; without it installed (or with
`WHEEL_DEV_SERVER=1`) it falls back to Flask's development server.

### Tests

The API has a [`pytest`](https://pytest.org) suite covering accounts,
sessions, single sign-on, wheel creation and sharing, the
round/veto/confirm handshake, storage and migration, backups,
translations and the admin guardrails. Each test runs against a
throwaway data directory, so it never touches your real data:

```bash
pip install pytest
python3 -m pytest
```

The suite also runs on GitHub Actions when a pull request is opened
([`.github/workflows/tests.yml`](.github/workflows/tests.yml)) — only
then, not on later pushes or merges; re-run it from the PR's checks or
the Actions tab when needed.

## 🐳 Running with Docker

Prefer a container? Each [release](https://github.com/bobvmierlo/wheel-of-choice/releases)
is published as a multi-arch image (amd64 **and** arm64, so it runs on a
Raspberry Pi) to both **GitHub Container Registry** and **Docker Hub**:

| Registry | Image |
| --- | --- |
| GHCR | `ghcr.io/bobvmierlo/wheel-of-choice:latest` |
| Docker Hub | `bobvmierlo/wheel-of-choice:latest` |

The shipped [`docker-compose.yml`](docker-compose.yml) brings the whole
app — Flask, push notifications and calendar support included — up with
one command:

```bash
docker compose up -d
# then open http://<host>:8000
```

It stores all your accounts, wheels and history in a named `wheel-data`
volume, so they survive `docker compose down` and upgrades. Plain Docker
works too:

```bash
docker run -d -p 8000:8000 -v wheel-data:/data \
  ghcr.io/bobvmierlo/wheel-of-choice:latest
```

Pin a specific version by swapping `:latest` for a release tag
(e.g. `:1.0.0`). Set any [environment knob](docker-compose.yml)
(`VAPID_SUBJECT` for push, `WHEEL_TZ` …) with `-e` or the compose
`environment:` block, and change the published port with the usual
`-p 9000:8000`.

**Updating a container**: pull the newer image and recreate —
`docker compose pull && docker compose up -d`. The admin panel shows the
running version and flags when a newer release is out, but the in-app
"Update & restart" button is for the git/systemd install below; a
container tells you to pull a new image instead.

**Building locally** (e.g. before the first release exists): comment out
`image:` in the compose file and uncomment `build: .`, or
`docker build -t wheel-of-choice .`

The app still speaks plain HTTP — put it on your home network or behind a
TLS reverse proxy, not naked on the open internet.

### Publishing the images (maintainers)

Publishing on each release is automated by
[`.github/workflows/release.yml`](.github/workflows/release.yml): when you
publish a GitHub release it writes the tag into
[`__version__.py`](__version__.py), then builds and pushes the image to
both registries. GHCR uses the built-in token; Docker Hub needs two repo
secrets under **Settings → Secrets and variables → Actions**:
`DOCKERHUB_USERNAME` and a write-scoped `DOCKERHUB_TOKEN`.

## Deploying to a Linux server

The repo ships with a small [Flask](https://flask.palletsprojects.com)
server ([`server.py`](server.py), code in [`wheelapp/`](wheelapp)) and a ready-made systemd unit
([`deploy/wheel-of-choice.service`](deploy/wheel-of-choice.service)), so
deploying to any Linux box — an Ubuntu LXC, VM, Raspberry Pi, … — takes
three steps:

### 1. Get the code and Flask

```bash
sudo apt update && sudo apt install -y git python3-flask python3-waitress
sudo git clone https://github.com/bobvmierlo/wheel-of-choice.git /opt/wheel-of-choice
```

(Prefer pip? `pip install -r requirements.txt` in a venv works too —
then adjust `ExecStart` in the unit file to the venv's python.)

### 2. Try it

```bash
python3 /opt/wheel-of-choice/server.py
```

Open `http://<server-ip>:8000` — you should see the wheel. Ctrl-C to stop.

### 3. Make it a service

```bash
sudo cp /opt/wheel-of-choice/deploy/wheel-of-choice.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now wheel-of-choice
systemctl status wheel-of-choice   # should say "active (running)"
```

The service starts on boot, restarts on failure, and runs as an
unprivileged dynamic user with a read-only view of the system.

**Updating** to the latest version:

```bash
cd /opt/wheel-of-choice && sudo git pull && sudo systemctl restart wheel-of-choice
```

Or let the admin do it from the app: install the updater units once —

```bash
sudo cp /opt/wheel-of-choice/deploy/wheel-of-choice-update.service \
        /opt/wheel-of-choice/deploy/wheel-of-choice-update.path /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now wheel-of-choice-update.path
```

— and the 🛠️ Admin panel's "Update & restart server" button does the
pull-and-restart for you. (The app itself runs sandboxed without sudo;
the button drops a flag file in the state directory, which the path unit
watches and acts on as root.) The panel also checks the git remote in the
background and flags — with a 🆕 dot on the **🛠️ Admin** button and a note
in the Server section — when a newer commit is waiting to be pulled.

**Changing the port**: set `PORT` (and, if needed, `HOST`) in the
environment — add `Environment=PORT=9000` to the unit file, or pass
`-e PORT=9000` to Docker — then restart. No code edit required.

The service stores accounts, wheels and history in
`/var/lib/wheel-of-choice/` (via systemd's `StateDirectory`), so
your data survives updates and restarts. Accounts keep casual visitors
out, but the app still speaks plain HTTP — run it on your home network
(or behind a reverse proxy with TLS), not naked on the open internet.

## 🔔 Push notifications (optional)

The app can ping members' phones when something happens on a shared
wheel: *"🎡 Emma spun 🇵🇹 Portugal — are you in, or is this your veto?"*,
*"🙅 Bob vetoed 🇫🇷 France — spin again!"*, *"🎉 🇮🇹 Italy it is!"*,
*"➕ Kim added 🍜 Pho 88"*. It uses **standard Web Push with VAPID
keys**, which means:

- your server signs every message itself and sends it **directly** to
  the push endpoint each browser registers — Apple's relay for iPhones,
  Google's for Chrome, Mozilla's for Firefox. There is **no Firebase
  project, no Google/Apple developer account, and nothing to sign up
  for** — the messages do pass through the platform relay (that's how
  phones get woken), but they're end-to-end encrypted, so the relay only
  sees ciphertext;
- everything else stays on your box: subscriptions live in the database,
  and the signing key is a single PEM file in the data directory.

### One-time server setup

1. **Install [pywebpush](https://github.com/web-push-libs/pywebpush)**
   next to Flask (without it the app runs fine, just without pushes):

   ```bash
   sudo pip3 install pywebpush        # add --break-system-packages on Debian 12+
   # or, if you run the server from a venv: pip install -r requirements.txt
   ```

2. **Set a contact address** (optional but recommended): the VAPID
   `sub` claim tells the push relays how to reach you if your server
   misbehaves. Uncomment the `VAPID_SUBJECT` line in
   [`deploy/wheel-of-choice.service`](deploy/wheel-of-choice.service)
   and put your own `mailto:` address in, or export it before running
   `server.py` by hand.

3. **Restart the server.** That's it — the VAPID keypair is generated
   automatically on first use and stored as `vapid-private-key.pem`
   next to the database. **Keep that file**: it's what all subscriptions
   are bound to, and losing it (e.g. wiping the data dir) silently
   breaks every enabled device until people toggle 🔔 off and on again.

### The HTTPS requirement

Push (and service workers in general) only work on a **secure origin**:
`http://localhost` is fine for development, but phones need the real
site served over **HTTPS with a certificate they trust**. A self-signed
certificate on a LAN IP won't cut it on an iPhone — the practical route
for a self-hosted box is a (sub)domain pointing at it and a reverse
proxy that does TLS, e.g. [Caddy](https://caddyserver.com) (automatic
Let's Encrypt) or nginx + certbot, forwarding to `localhost:8000`. Your
server also needs *outbound* HTTPS to the push relays
(`web.push.apple.com`, `fcm.googleapis.com`, …) — no inbound ports
beyond your proxy.

### Turning it on, per device

Everyone chooses per device — notifications are personal, not
per wheel:

- **Android** (Chrome, Firefox, …): open the site, log in, tap **🔔** in
  the top bar → *Turn on for this device*. Installing the app
  (browser menu → *Add to Home Screen / Install app*) is optional but
  nice.
- **iPhone / iPad** (iOS 16.4 or newer): Apple only allows Web Push for
  installed web apps, so first open the site in **Safari** → Share →
  **Add to Home Screen**. Then open the 🎡 app *from the Home Screen*,
  log in, tap **🔔** → *Turn on for this device*, and allow the
  permission prompt. (In a plain Safari tab the 🔔 dialog shows these
  same steps instead of the button.)

### Troubleshooting

- *The 🔔 dialog says the server can't send notifications* — pywebpush
  isn't installed (or the server wasn't restarted after installing it).
- *No permission prompt on an iPhone* — the app wasn't opened from the
  Home Screen icon, or iOS is older than 16.4.
- *Notifications stopped after restoring a backup onto a fresh box* —
  backups made from the admin panel carry the push key, so this only
  happens with an older backup (a bare `db.json`) or a hand-copied
  database without `vapid-private-key.pem`. Have everyone toggle 🔔 off
  and on again.
- *One device went quiet* — browsers rotate or expire subscriptions now
  and then. The app re-registers on every login and the server drops
  dead endpoints automatically, so a visit to the app usually heals it;
  otherwise toggle 🔔 off and on.

## 🗳️ Date polls & calendars (restaurant wheels)

Once a restaurant wheel lands on a place, you still have to agree on a
*night*. Open the pick from the 📖 spin history and hit **📅 Start a
date poll**: put up a handful of evenings, everyone ticks the ones they
can make, and any evening everyone ticked can be **locked in** with one
tap. It rides the same live sync and 🔔 notifications as the rest of the
wheel — a partner's vote or a locked date shows up within a few seconds,
and once it's locked you get **⬇️ Add to calendar (.ics)** and **📆
Google Calendar** buttons (both built on the spot, no account needed).

Polls work on their own — but they get nicer if members link a calendar,
so the date grid can pre-mark the evenings they're already busy.

### Linking a calendar (optional)

This uses your calendar's **secret iCal address** — read-only, no OAuth,
no Google Cloud project, nothing to sign up for. Your busy/free is worked
out on the server and shown **only to you**; the others just see the
dates you tick. The secret URL is stored on the server and never handed
back out to anyone (not even you — it's write-only once saved).

**One-time server setup** — install the two optional libraries (without
them, polls still work, just without the busy-evening hints):

```bash
sudo pip3 install icalendar recurring-ical-events   # --break-system-packages on Debian 12+
# or, from a venv: pip install -r requirements.txt
```

Busy evenings are judged in local time (Amsterdam, 17:00–midnight by
default).

**Three poll knobs are tunable live**, no restart or env editing needed —
open **🛠️ Admin → Date polls** (admins only):

- **timezone** — the [IANA
  zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)
  (e.g. `Europe/London`, `America/New_York`) busy evenings and poll dates
  are judged in; pick from the list;
- **when an evening starts** (0–23, default 17) — the hour from which a
  calendar event counts as a busy evening, for an early-bird or a
  later-dinner crowd;
- **how far ahead a poll reaches** (7–365 days, default 60) — how far
  into the future you can put candidate evenings up.

Changes are saved to the server's database and take effect immediately
for new and in-progress polls. The `WHEEL_TZ`, `WHEEL_EVENING_FROM` and
`WHEEL_POLL_HORIZON_DAYS` env vars only set the starting defaults an admin
can then override.

**Where each provider hides the secret address:**

- **Google Calendar** — Settings → *(pick the calendar)* → *Integrate
  calendar* → **Secret address in iCal format**. (Heads-up: Google's ICS
  feed can lag a few hours behind live changes — fine for planning a
  dinner, not minute-accurate. Opening a poll fetches your feeds fresh;
  elsewhere their busy-sets are cached for 20 minutes.)
- **Outlook / Microsoft 365** — Settings → Calendar → *Shared calendars*
  → Publish a calendar → **ICS** link.
- **Apple iCloud** — share the calendar as a *Public Calendar* and copy
  the `webcal://` link (the app turns it into `https://` for you).
- **Nextcloud** — calendar → … → *Copy private link* (the `?export`
  `.ics` one).

**Then, per person:** open **📆** in the top bar, paste the address, give
it a label, and *Link this calendar*. You can link up to four (home,
work, partner's shared calendar…). Everything you link is yours alone —
each member does this on their own account.

### Troubleshooting

- *No 📆 button* — the `icalendar` / `recurring-ical-events` libraries
  aren't installed, or the server wasn't restarted after installing them.
- *"couldn't read that calendar"* — it must be an `https://` (or
  `webcal://`) address the server can reach; double-check you copied the
  **secret/private** iCal URL, not the calendar's web page.
- *Busy evenings look off by an hour or on the wrong day* — set the
  timezone in **🛠️ Admin → Date polls** (or the `WHEEL_TZ` default).
- *All-day events don't mark me busy* — on purpose: birthday and
  public-holiday calendars would otherwise paint whole weeks red. Only
  timed evening events (from the evening-start hour, 17:00 by default —
  see **🛠️ Admin → Date polls**) count.

## ✨ Restaurant suggestions

On a restaurant wheel, **✨ Suggestions** (next to *Manage the wheel*)
lists good places near a postcode you set for that wheel. It only uses
curated sources, because Google and Tripadvisor ratings are too noisy:

- **MICHELIN Guide**: stars, Bib Gourmand and the 🌿 Green Star, plus
  "selected" restaurants if you tick that. The data comes from the
  community-maintained export at
  [ngshiheng/michelin-my-maps](https://github.com/ngshiheng/michelin-my-maps).
  The server downloads it at most once a week and keeps a trimmed copy in
  `data/cache/michelin.json`.
- **Gault&Millau**: restaurants that score at least your minimum out of
  20. These come from the map data of the Benelux guide
  (gaultmillau.be), which covers the Netherlands too. A restaurant that
  is in both guides shows up once, with both badges.
- **Food blogs**: recent posts about eating out in towns near you, such as
  new openings, pop-ups and dinners in unusual places. The posts come
  from the per-town RSS feeds of [Culy](https://www.culy.nl) and
  [Bart's Boekje](https://www.bartsboekje.com), plus Bart's Boekje's
  pop-up feed. Every town and municipality in your radius is considered,
  and Culy's list of tags decides which of those the blogs have written
  about. That way a village postcode still reaches the cities nearby,
  and towns the blogs tag under another name (`'s-Hertogenbosch` →
  `den-bosch`) are matched too. A post only counts when it is tagged with
  a town in your radius. Pop-ups come and go, so check the date. Both
  blogs mostly cover the Randstad and the larger cities in Brabant and
  Gelderland; in rural areas expect fewer posts.
- **📌 Exceptions**: places you always want suggested, whatever the guides
  say, such as a garden pop-up or a dinner at the zoo. Exceptions are
  shared with everyone on the wheel, and you can turn a blog post into
  one with a single tap.

You can filter by budget (€ to €€€€), distance and minimum Gault&Millau
score. ➕ puts a suggestion on the wheel with its address, a note on why
it is good and links to the guide pages. ✕ hides a suggestion for
everyone on the wheel, and you can bring hidden ones back.

Dutch postcodes are looked up with the Kadaster's free
[PDOK Locatieserver](https://api.pdok.nl/bzk/locatieserver/search/v3_1/ui/),
which also lists the towns and municipalities nearby for the blog feeds. Postcodes in other
countries go to OpenStreetMap's Nominatim, and blogs then only use the
postcode's own town. Every outside host is fixed in the code, never taken
from a user. Lookups are cached for six hours, and a source that is down
drops out while the rest still shows.

Server admins can change the sources with environment variables:

| Variable | Default | |
|---|---|---|
| `WHEEL_MICHELIN_CSV_URL` | the michelin-my-maps CSV | set it empty to switch MICHELIN off |
| `WHEEL_GAULTMILLAU_HOSTS` | `https://www.gaultmillau.be` | comma-separated; empty switches it off |
| `WHEEL_BLOG_SOURCES` | Culy + Bart's Boekje | JSON list of `{"name", "town_feed": "https://…/tag/{town}/feed/", "feeds": [...]}` |

The Gault&Millau data and the blog feeds are read the way their own
websites read them. If either site changes, that source drops out
until the code is updated.

## 🔍 Restaurant location search (optional)

When you add a restaurant, the location field can look the place up on
Google Maps — search by **name or address**, pick the right one from the
list, and the app pins that exact place. Its precise, Google-formatted
address is then what lands in the **calendar invite** (the .ics and Google
Calendar buttons, and the date-locked push) when everyone settles on a
night, and the 📍 link on the pick points straight at the place on Maps
instead of a name search.

This one feature needs a **Google Maps Platform API key** — unlike the
calendar linking above, there's no way around Google here, because the
place data comes from Google. It's **off until an admin adds a key**;
without one the location field is just a plain address box you type into.
The key lives **only on the server** and is used to proxy the searches, so
it's never exposed to members' browsers.

### Getting a key from the Google Cloud Console

1. **Create (or pick) a project** at
   [console.cloud.google.com](https://console.cloud.google.com) — top bar
   → the project dropdown → *New Project*.
2. **Enable billing for the project.** The Places API is a paid API and
   won't return results without a billing account attached (*Billing* in
   the console). Google gives every account a recurring **free monthly
   usage allowance**, which comfortably covers a household adding
   restaurants now and then — but the card on file is mandatory. Set a
   **budget alert** (Billing → *Budgets & alerts*) if you want a safety
   net.
3. **Enable the *Places API (New)*.** Go to *APIs & Services* → *Library*,
   search for **“Places API (New)”**, and click **Enable**. This is the
   one the app uses (the text-search endpoint
   `places.googleapis.com/v1/places:searchText`). Note it's a *different*
   product from the older, legacy **“Places API”** — enabling only the
   legacy one won't work, so make sure you pick the **(New)** entry.
4. **Create the key.** *APIs & Services* → *Credentials* → *Create
   credentials* → **API key**. Copy the `AIza…` string it gives you.
5. **Lock the key down** (strongly recommended — an unrestricted key that
   leaks can be run up on someone else's projects). Click the key to edit
   it:
   - **Application restrictions → IP addresses.** The app calls Google
     **from your server**, not from browsers, so restrict the key to your
     server's public IP address(es). (Do *not* use an “HTTP referrers”
     restriction — that's for keys used in browser JavaScript, which this
     isn't.)
   - **API restrictions → Restrict key** → tick **Places API (New)** only,
     so a leaked key can't be used against anything else.

### Turning it on

Open **🛠️ Admin → Restaurant location search**, paste the key into the
**🔑 Maps API key** field, and **Save**. Search lights up for everyone on
the server straight away — no restart. To switch it back off, clear the
field and save; existing restaurants keep whatever address they already
have.

### Troubleshooting

- *“maps search failed — the server's API key may be invalid, or the
  Places API isn't enabled for it”* — the key is wrong, billing isn't
  enabled on the project, or you enabled the legacy *Places API* instead
  of ***Places API (New)***. Re-check steps 2–3.
- *No results for a place you know exists* — try the name **with the town
  or street** (“Trattoria Roma, Utrecht” rather than just “Trattoria
  Roma”); text search leans on the extra context.
- *Searches worked, then started failing* — if you added an IP
  restriction, confirm it lists your server's **current** public IP (it
  can change on some hosts), and that the key is restricted to *Places API
  (New)*, not a different Places product.
- *The 🔍 button opens Google Maps in a new tab instead of showing a list*
  — no key is configured on this server (that's the built-in fallback);
  add one in the admin panel to get inline results.

## 🔐 Single sign-on (optional)

Wheel of Choice can let people log in through an **OpenID Connect**
identity provider. It's written and tested against **Authentik**, but any
standards-compliant provider (Keycloak, Authelia, Zitadel, …) works the
same way. Password log-in keeps working alongside it. No extra Python
packages are needed.

### 1. Give existing accounts their e-mail address

The first time someone signs on, they're matched to the local account
with **the same e-mail address** as their identity at the provider — from
then on the link is permanent (it's stored against the provider's stable
user id, so a later e-mail change at either side doesn't break it). So
before switching SSO on, make sure every existing account has its e-mail
address: users can add it themselves under **🔑 → E-mail address**, or an
admin can set it under **🛠️ Admin → ✉️ E-mail** next to each account.

Someone whose e-mail differs between the two can log in with their
password and use **🔑 → Single sign-on → Link** to attach their provider
identity by hand.

### 2. Create the provider in Authentik

In Authentik: **Applications → Providers → Create → OAuth2/OpenID
Provider**:

- **Client type**: *Confidential*.
- **Redirect URIs**: the address shown in **🛠️ Admin → Single sign-on**
  as *Redirect URI* — `https://<your-app>/api/auth/oidc/callback`.
- **Scopes**: the defaults (`openid`, `email`, `profile`) are what's used.
- Then create an **Application** that uses this provider (and bind the
  users/groups who may use it, if you want to restrict it).

Note the provider's **Client ID**, **Client Secret** and **OpenID
Configuration Issuer** (looks like
`https://auth.example.com/application/o/<app-slug>/`).

### 3. Turn it on

Open **🛠️ Admin → Single sign-on**, paste the issuer, client ID and
secret, and save. **Test connection** checks the issuer can be reached.
The login screen now shows a **🔐 Log in with …** button (the text is
yours to choose). Behind a reverse proxy, fill in **Public URL** (e.g.
`https://wheel.example.com`) so the redirect URI uses your public
address instead of the internal one.

The same settings can come from environment variables instead (handy in
`docker-compose.yml`); values saved in the admin panel take precedence:
`WHEEL_OIDC_ISSUER`, `WHEEL_OIDC_CLIENT_ID`, `WHEEL_OIDC_CLIENT_SECRET`
and `WHEEL_PUBLIC_URL`.

### How accounts are matched

1. An account already **linked** to this identity → logged straight in.
2. **Match by e-mail** (on by default): the account with the same
   e-mail address gets linked and logged in. By default only when the
   provider marks the address as verified (`email_verified`); if yours
   doesn't send that and you trust its addresses, untick **Only verified
   e-mail**.
3. Otherwise a **new account** is created — only where a password
   sign-up would be allowed too (registration open, or an invite link was
   followed), or when **New accounts via SSO** is ticked. Its name comes
   from the provider's username. Such accounts have no password; they can
   set one under 🔑 if they like.

An admin can **Unlink SSO** on any account (e.g. after a mismatch); its
next sign-on matches by e-mail again. Logging out of the app doesn't log
you out of the provider.

### Switching password log-in off

Once everyone signs on through the provider, tick **🚫 Password log-in
off** in **🛠️ Admin → Single sign-on**. The login screen then shows only
the sign-on button; logging in, registering and changing passwords with
a name or e-mail stop working (people already logged in stay logged in).
The panel lists which accounts aren't linked yet; they can still get in
through sign-on as long as their e-mail address matches.

Guard rails, so the server can't lock itself out:

- You can only switch it off with SSO fully configured **and your own
  account linked** (🔑 → Single sign-on → Link).
- If SSO stops being configured (e.g. the secret is cleared), passwords
  come back on automatically.
- **Break-glass**: if the provider is down or broken, restart the server
  with `WHEEL_FORCE_PASSWORD_LOGIN=1` (e.g. in the compose
  `environment:` block). Passwords work again until you remove it.

### Troubleshooting

- *“the provider calls itself … — put exactly that in the issuer field”*
  — copy the issuer from Authentik verbatim, trailing slash included.
- *“an account with … exists, but the identity provider doesn't vouch that
  the address is verified”* — the provider sent `email_verified: false`.
  Either mark e-mails verified in the provider, untick **Only verified
  e-mail**, or have the user link by hand from 🔑.
- *“this sign-in was started in another browser”* — the round trip has to
  finish in the browser that started it (it's bound by a short-lived
  cookie); on iOS, an installed Home Screen app and Safari count as two
  browsers. Start again from the same place.
- *Authentik says the redirect URI is invalid* — the URI in Authentik must
  match the one in the admin panel exactly; set **Public URL** if the
  admin panel shows an internal address or `http://`.

## 💾 Backup & restore

**🛠️ Admin → Backup → 💾 Download backup** gives you one JSON file with
everything the server knows: accounts, wheels, history, sessions, all
settings (single sign-on included) and the push-notification signing key
(`vapid-private-key.pem`). It contains password hashes, the SSO client
secret and that key, so keep it as safe as the server itself.

To restore:

- **On a running server**: **🛠️ Admin → Backup → 📤 Restore from
  backup…** replaces all data. You stay logged in if your account is in
  the backup.
- **On a brand-new server** (e.g. a fresh container with an empty
  volume): the very first screen offers **📤 Restore from backup…**. No
  account is needed: upload the file, then log in as before. Phones keep
  their notifications because the push key comes back too. This option is
  only there while the server has no accounts at all, the same window in
  which the first visitor could register and become admin anyway. So on
  an internet-facing box, restore straight after starting it.

Backups from older versions (a bare `db.json`) still restore; they just
don't carry the push key, so the server keeps the one it has.

### Automatic daily backups

The server also writes a full backup (same format) into
`data/backups/` once a day and keeps the newest few — 7 by default; set
the number, or 0 to switch it off, under **🛠️ Admin → Backup →
Automatic backups**. The panel lists them with **💾 Download** and
**↩️ Restore** (roll the whole server back to that day). They sit on the
same disk as the database, so they protect against mistakes and bad
updates rather than a lost disk: still download a backup now and then,
or back up the whole data volume.

## 🌐 Translations

The app speaks English and Dutch. It picks the language from the
browser; the menu at the top left switches (and remembers it). Error
messages from the server and push notifications follow along — each
person gets notifications in their own language.

**Adding a language is one file.** English is the source: every text in
the app is its own key. A language file maps those English texts to
the new language:

```jsonc
// locales/de.json
{
  "_language": "Deutsch",
  "messages": {
    "Log in": "Anmelden",
    "Hi {name} — let's build your first wheel 🎡": "Hallo {name} — bauen wir dein erstes Rad 🎡"
  }
}
```

Drop it in [`locales/`](locales) and restart nothing: the language menu
picks it up. Copying [`locales/nl.json`](locales/nl.json) and translating
its values is the quickest start. Keep the `{placeholders}` and any HTML
tags as they are; anything left out simply shows in English. To see
what a file still lacks:

```bash
python3 -m wheelapp.i18n_keys check de
```

For developers: in the frontend, wrap visible text in `t('…')`
(`t('Hi {name}', { name })`), use `tn(n, 'one form', '{n} other form')`
for counts, and `N_('…')` to mark constants that are translated where
they're shown. Text in `index.html` is translated automatically. On the
server, `abort(…)` messages are translated as they are; use
`i18n.msg('… {x} …', x=…)` for messages with values in them. The test
suite fails when `nl.json` misses a text or keeps one that's no longer
used.

## Seed data & sources

The two starting catalogues —
[`seed-destinations.json`](seed-destinations.json) (~85 countries plus a
handful of European regions like the Cotswolds, Alsace and Tuscany) and
[`seed-citytrips.json`](seed-citytrips.json) (~125 cities) — were
**hand-curated for this app**, not imported from an external dataset.
(Restaurant wheels have no catalogue on purpose — every entry is yours.)
The tags are subjective editorial estimates meant to make the wheel
useful on day one, roughly:

- `budget` — typical price level for visitors from Western Europe
  (accommodation, food, getting around; flights not included);
- `vibes` — what the place is best known for as a trip;
- `seasons` — when a visit is usually at its best (e.g. Mediterranean
  summers, Alpine winters);
- `near` — the home regions from which it's realistically reachable by
  car or train.

Treat them as conversation starters, not travel advice — and correct
anything you disagree with in ⚙️ Manage the wheel.

For sources, every seeded destination starts with links to its
[Wikivoyage](https://en.wikivoyage.org) travel guide and
[Wikipedia](https://en.wikipedia.org) article, shown in the spin result
and in the info view behind every spin-history entry. You can replace or
extend these per destination with your own links (official tourism
sites, blogs, hotel pages, …) via ✏️ edit.

## Customising

- The starting catalogues live in
  [`seed-destinations.json`](seed-destinations.json) (holidays) and
  [`seed-citytrips.json`](seed-citytrips.json) (city trips) — used to
  seed a travel wheel when it's created; after that, edit entries in the
  app itself (⚙️ Manage the wheel). Each entry's `near` list names the
  home regions from which it counts as "regional" (reachable by car or
  train); the creation questions recompute distances from the answers.
  Entries with `"enabled": false` are niche picks that start off the
  wheel — except for homes they're regional to, where a local gem starts
  on it.
- The wheel types and the tag/onboarding vocabulary (`budget`,
  `distance`, `vibes`, `seasons`, `party`, home regions, roam ranges)
  are defined at the top of [`wheelapp/core.py`](wheelapp/core.py).
- The server code lives in [`wheelapp/`](wheelapp), one module per area
  (`storage`, `accounts`, `oidc`, `push`, `calendars`, `wheel_api`,
  `rounds`, `entries`, `polls`, `admin_api`, `backup`, `i18n`, …);
  [`server.py`](server.py) is just the entry point.
- Colors and styling live in [`styles.css`](styles.css); the frontend
  logic is in [`app.js`](app.js) (loaded as an ES module), with the admin
  panel in [`admin.js`](admin.js), the account and calendar screens in
  [`account.js`](account.js), translations in [`i18n.js`](i18n.js), the
  shared constant tables in [`constants.js`](constants.js) and the
  pure, state-free helpers in [`utils.js`](utils.js). No build step —
  the browser loads the modules directly.
