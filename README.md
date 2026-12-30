# ThinkBeyond AI — Find Clients | Cloud integration release candidate

**Owner approved preparing the original Google Maps scraper for public use and confirmed appropriate data-use permission. No server account has been supplied. No billing, upload to a public server, or modification of the live website has occurred.**

This package preserves the **Google Maps Scraper Kit v2.5.2** source and the previously tested ThinkBeyond viewer upgrade. The public dashboard uses the original background job API; it does not switch to OpenStreetMap, simulate results or claim to run Chrome in Cloudflare.

## START HERE

Open `Preview.html` in a browser to review the ThinkBeyond design. This standalone preview is import-only until a server is connected. A permitted CSV/JSON can be imported entirely in the browser. It does not use a sample database. The actual online job workflow is implemented in the storefront files and backend, not in the preview's disconnected state.

## Architecture
Existing ThinkBeyond website (Cloudflare Worker) → protected HTTPS gateway (separate Linux container) → original Python + Chromium engine on loopback → persistent job/result storage.

The existing kit store/checkout is unchanged. The generated overlay adds a separate `/find-clients` route and a single top-navigation link only when explicitly enabled and configured. It handles the real background queue, one job per city, three business categories per city, city suggestions, language, country, depth, email/social collection, progress, cancellation, inline result list, filters, business contacts, direct Google Maps location links, official Share embed and CSV/JSON export. The data originates from the existing engine, not from a substitute source. All public results depend on your permission, Google availability and search conditions.

### Controlled differences from the personal tool
- Default public limits: up to 3 search jobs per browser per rolling 24 hours and 20 total per rolling 24 hours; up to 4 queued/working jobs; one active original engine worker. Limits are configurable downward or upward only with host capacity and permission. A user clearing cookies starts a new browser identity, but total quota still applies on persistent storage.
- Search depth at most 5 (about 20 places per batch, not guaranteed); 60–600 seconds requested search time, with the original engine's bounded grace/website pass. The gateway returns supported public business fields, not review text or owner profiles. There is a 500-row/3-MB output cap per job. Missing websites must be verified, not treated as proof.
- Proxies are not accepted from public visitors; no arbitrary proxy or internal network access is forwarded. The optional Render websites (Playwright) setting is disabled by default; only enable it after installing the upstream optional dependencies and verifying safe outbound network policy, resource capacity and permitted usage. The original kit remains unchanged and supports the original local options separately.
- Public jobs are isolated using a secure browser session cookie and a server-side ownership database. Jobs and results expire after 7 days. This requires a persistent volume. Quotas and ownership can reset if the hosting service discards its disk. Do not use ephemeral staging as a production service.
- Map links use actual Google Maps, without an API key. The embedded Google map is the original Share → Embed a map workflow; it is not an automatic full multi-pin map. CSV is UTF-8 and protected against spreadsheet formula injection. Google Sheets can open/import it.
- The upstream AGPL-3.0 licence and all relevant notices/credits are retained. For a public free deployment the corresponding source must remain accessible to all service users; this release includes a source ZIP and a source download link. Do not use the AGPL version as a closed-source white-labelled proprietary service without appropriate separate licence. The existing storefront is not included in the source archive: only the independently prepared Find Clients integration, gateway, complete kit and build/test scripts.

## Deploy without activating billing

A server is necessary for this original engine. There is **no server provisioned** in this release. The optional `render.yaml` is configured for **free staging only**, with searches disabled until an operator sets explicit permission and is ready to test. Render documents free Docker hosting with no card required; 512 MB RAM/0.1 CPU, sleep after 15 idle minutes, ephemeral filesystem, and possible restart. That may not reliably run Chromium and cannot preserve history. Therefore do not promise this as a permanent, free public service. See <https://render.com/hosting/docker>, <https://render.com/docs/free> and <https://render.com/docs/compute-plans>.

### Step A — free isolated staging, once an account is supplied
1. Upload the release, including the supplied corresponding-source archive, to an authorized repository. Use a free Docker-capable web service; if choosing Render use the included staging Blueprint or set root directory `backend`, Dockerfile `Dockerfile`, plan Free, and health check `/live`. Do not add a payment method or paid disk. The owner must review plan and terms. The package is not tied to this host.
2. Set a long random secret `TB_GATEWAY_KEY` (at least 32 characters). Render Blueprint generates it. Copy the exact value only into the Cloudflare Worker **secret**; never into public JS, repository, chat or URL. The service starts the private upstream engine with an independently generated key.
3. Set `TB_PUBLIC_USE_AUTHORIZED=yes` only after appropriate permission has been confirmed and the corresponding source archive matches the running version. Do not activate if permission expires. `TB_BROWSER_SITES_ENABLED` should remain off. For small tests leave the staging caps at 5 global/2 per browser.
4. Verify the gateway's assigned HTTPS URL, certificate and authenticated `/health` response. Do not publish port 8080 or forward any engine API directly. A no-auth `/live` endpoint is only a process liveness probe; it reveals no records.
5. In an isolated Worker preview/version, configure the integration as below. Run a small permitted test search, verify it finishes, view results, export, and test a different browser session. Measure memory, CPU, delays and disk persistence. If free host cannot handle Chrome, stop and report; do not upgrade or add billing without permission. Staging tests may lose jobs on idle/restart.

### Optional isolated Render staging UI
Set `TB_STAGING_UI=yes` and `TB_STAGING_ORIGIN` to the exact Render HTTPS origin with no trailing slash. This serves the same dashboard at `/find-clients` without changing the storefront or copying the backend key to a separate service. Same-origin session cookies and the gateway quotas isolate jobs. This publicly reachable, limited test page is not production; disable the flag once testing is finished. The bundled staging assets are copies of the storefront dashboard, with return links to the live store and a staging notice.

### Step B — durable production server (only after staging passes)
Use a server/container with HTTPS, persistent volume mounted at `/data`, sufficient Chromium memory, no private network/metadata access from the browser, and appropriately configured request rate controls. Start using the supplied Dockerfile and compose file. The Compose mapping binds only on host loopback; use an operator-configured TLS reverse proxy. Keep the engine API loopback-only. A production resource plan must be verified as free if zero spending is required. Do not advertise unlimited/free-forever service.

From `backend` on a suitable server:
```sh
# Set TB_GATEWAY_KEY securely using your host's secret facility.
# Keep permission flag off until authorized readiness review.
docker compose up -d --build
```

A platform-managed Docker image launches `start.py`, supervises the exact upstream engine and gateway, and exposes only gateway port `PORT` (defaults to 8787); port 8080 remains loopback. The source archive is shipped in the image. Do not mount the owner's personal local job directory; this is a separate installation.

### Step C — existing storefront connection
1. Retrieve the actual current ThinkBeyond live Worker version, complete source and bindings, and archive it for rollback. Do not deploy an old ZIP or replace the active code. The earlier homepage patch already wraps `worker_default.fetch`; append the generated `store/worker-overlay.js` after existing overlays only after checking the current export and navbar. Never patch the checkout/payment route.
2. Set Worker secret `TB_GATEWAY_KEY` to match backend. Set plain variable `TB_GATEWAY_URL` to the exact HTTPS origin with no path (for example the assigned server hostname). Set `FIND_CLIENTS_ENABLED=enabled` only in the isolated candidate at first. `FIND_CLIENTS_PREVIEW=enabled` without the gateway config exposes the page for design/import-only preview without changing the homepage nav. Do not publish disconnected search.
3. Run isolated end-to-end tests, including real authorized search, quota limit, Google Maps location links, inline iframe and CSV, mobile layout, existing store links, pricing and checkout, server restart and ownership persistence, and source ZIP download.
4. Verify production persistent storage, egress restrictions, quotas, privacy and service availability; publish the new version only once the owner has reviewed the result. Keep rollback version ready. Failure: disable `FIND_CLIENTS_ENABLED` or roll back. Other store routes remain unchanged by the overlay.

## Local Windows edition
The local ZIP is served at `/download/thinkbeyond-ai-lead-scraper.zip`. It contains the complete version-pinned kit, the tested ThinkBeyond viewer, simple Windows start/stop/status launchers, documentation and AGPL source. There is no web-gateway quota in the local edition. Real-world data-source limits and computer performance still apply. Regenerate it using `python build_local.py` before creating the corresponding source archive.

## Build and test

- `store/find-clients.html/css/js` are the dashboard source.
- `store/build-overlay.py` generates `store/worker-overlay.js`.
- `backend/kit/` contains the complete original engine and previous viewer upgrade.
- `backend/gateway.py` implements authenticated, isolated session-owned jobs.
- `backend/start.py`, Dockerfile and Compose configuration run backend.
- `tests/` includes gateway, real engine HTTP, Worker integration and UI logic tests.
- `render.yaml` is a no-billing staging example, not a deployed service.
- `backend/corresponding-source.zip` contains the matching source, licence and build scripts; regenerate with `python3 pack_source.py` after any change before deployment.

Test outcome: 16 new integration/contract/UI logic tests passed; upstream suites completed 275 passed and 3 skipped (optional browser or environment-dependent tests). Upstream tests printed some existing resource warnings. The automated tests do not run real Google scraping; browser binaries and Docker are unavailable in the preparation environment. The actual engine's HTTP API and queue were exercised with a fictional fixture and verified session isolation. A real Google search and rendered desktop/mobile browser check remain obligatory before going live.

Run:
```sh
python3 tests/test_gateway.py
python3 tests/test_real_engine.py
node --test tests/test_worker.mjs tests/test_frontend.mjs
```

## Attribution and source
Google Maps Scraper Kit, originally by Mahanaicoach, <https://github.com/mahanaicoach/google-maps-scraper-kit>; AGPL-3.0. Preserve all upstream kit notices and credits in `backend/kit/`. This new integration release is also provided under AGPL-3.0 as a separate package. No user keys, live job data, or payment credentials are included.
