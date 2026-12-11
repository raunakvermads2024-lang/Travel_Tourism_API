# Explore India: geo-semantic discovery

## Deploy to Vercel

The repository includes a Vercel FastAPI entry point at `api/index.py` and a `vercel.json` that routes requests to it and bundles the templates and static assets.

1. Push this project to a GitHub, GitLab, or Bitbucket repository, then import it from [Vercel New Project](https://vercel.com/new). Keep `.env` out of source control; it is ignored by Git.
2. In the Vercel project settings, add the values you use for `GEMINI_API_KEY`, `GOOGLE_PLACES_API_KEY`, `MAPPLS_API_KEY`, and `GOOGLE_CLIENT_ID`. Add a new random `SESSION_SECRET` and set `COOKIE_SECURE=true`.
3. For Google sign-in, add the deployed HTTPS site URL to the OAuth Web Client's authorized JavaScript origins.
4. Deploy. The Python runtime installs packages from `requirements.txt`; each push to the connected branch triggers a deployment.

**Database limitation:** if `DATABASE_URL` is not set, Vercel uses a SQLite file in `/tmp` so a preview can start. Vercel function storage is temporary, so accounts and database changes can disappear and are not shared reliably between function instances. Set `DATABASE_URL` only after migrating to a durable database and adapting the SQLite-specific migration/index code; this application currently relies on SQLite R*Tree triggers and is not directly compatible with PostgreSQL. Do not use the temporary SQLite fallback for production accounts or user data.

For Vercel's current Python runtime and Git/CLI deployment instructions, see [FastAPI on Vercel](https://vercel.com/docs/frameworks/backend/fastapi).

The current application uses FastAPI, SQLAlchemy, and SQLite. Destination discovery is implemented on that stack; it does not require a hosted vector database or GIS service.

## Architecture

- `destinations` stores normalized places and optional logistics, fees, tags, ratings, source IDs, and serialized embeddings.
- SQLite's R*Tree virtual table (`destination_geo`) narrows coordinate searches to a bounding box. Python then applies an exact Haversine radius check.
- Search ranks the geographically eligible set with cosine similarity, proximity, and rating. Embeddings use OpenAI `text-embedding-3-small` when `OPENAI_API_KEY` is configured, otherwise an installed `sentence-transformers` model, otherwise a deterministic dependency-free vector fallback. The fallback is useful for keyword and synonym matching, but is not a neural language model.
- `GET /api/search` accepts a natural-language query and either coordinates or a city fallback. City fallback attempts Nominatim geocoding so the radius can be applied; if geocoding is unavailable, it searches records whose city matches.
- The frontend requests browser location only after the user presses **Use my location**. Results include available details, an approximate distance-based travel estimate, nearby indexed places within 3 km, and optional weather/AQI.

SQLite is suitable for this single-app project and modest datasets. For a production multi-user service, migrate to PostgreSQL + PostGIS + pgvector and use spatial/vector indexes instead of scanning the SQLite candidate set.

## Start the website

From the project directory:

```powershell
python -m uvicorn --app-dir . main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in a browser running on the same computer.

## Google sign-in and user database

The login page supports email/password registration and sign-in, as well as Google Identity Services. Passwords are salted and hashed with Python's `hashlib.scrypt`; the original password is never stored. Successful logins are appended to `login_events` with the user ID, sign-in method, and timestamp. The `users` table also tracks account creation and the most recent login. Both tables live in the existing SQLite database (`tourism.db`). A signed, HTTP-only session cookie keeps the user signed in.

For Google sign-in, FastAPI verifies the ID token with Google, checks its audience and verified email, then creates or updates the account. The database stores Google's stable account ID, verified email, display name, and profile image URL; it never stores a Google password. Email/password accounts can be created and used without configuring Google OAuth.

To enable the Google button:

1. In Google Cloud Console, create or select a project and configure the OAuth consent screen.
2. Create an OAuth client with application type **Web application**. Add `http://127.0.0.1:8000` (and `http://localhost:8000` if you use that address) under **Authorized JavaScript origins**.
3. Copy `.env.example` to `.env`, set `GOOGLE_CLIENT_ID` to the Web client ID, and replace `SESSION_SECRET` with a long random secret. Do not put a client secret in frontend code; this Google Identity Services flow only needs the client ID.
4. Install dependencies with `python -m pip install -r requirements.txt`, then restart Uvicorn and visit `/login`.

For an HTTPS deployment, set `COOKIE_SECURE=true`, use a strong private `SESSION_SECRET`, and add the production HTTPS origin to the OAuth client. The local development fallback secret is not suitable for deployment. If `GOOGLE_CLIENT_ID` is unset, `/login` explains the setup requirement and does not render a nonfunctional sign-in button.

## Ingest India-wide places

The ingestion script iterates over 28 states and 8 union territories and imports OSM POIs, with optional Wikipedia summaries. Provider failures are logged and skipped; reruns upsert by OSM ID and normalized name/location.

```powershell
python scripts/ingest_india.py
python scripts/ingest_india.py --states Rajasthan Kerala
python scripts/ingest_india.py --with-wikipedia
python scripts/reindex_embeddings.py
```

Optional providers:

- Set `GOOGLE_PLACES_API_KEY` to include Google Places as an optional live search supplement. These results are returned per search and are not saved or used to build the local vector index.
- Set `OPENAI_API_KEY` and pass `--with-ai` for conservative structured extraction from retrieved source text, and to create OpenAI embeddings. Unknown values are left blank by instruction.
- `--with-wikipedia` retrieves one matching Wikipedia intro per OSM place; this can take a while and may not find a suitable page for every name.
- To use the local MiniLM encoder, install `sentence-transformers` and configure `SENTENCE_TRANSFORMER_MODEL` if desired. Without it or an OpenAI key, the deterministic local fallback is used.
- Run `reindex_embeddings.py` after changing descriptions/tags or switching embedding providers. It refreshes existing manual and ingested rows in batches.

The public data APIs have coverage gaps, rate limits, and inconsistent tags. The script does not claim complete coverage; inspect results and follow the source's attribution and usage requirements before public deployment. Google Places data is only fetched for live requests because Google's policy restricts bulk prefetching, indexing, and storing Places content outside the service; only permitted identifiers should be retained. Missing admission fees, schedules, transit, accessibility, or permit facts remain unknown instead of being invented. `estimated_travel_minutes` is a rough straight-line estimate at 30 km/h, not a routed driving or transit ETA. Current weather and AQI are fetched from Open-Meteo when available.

## API example

```text
GET /api/search?q=peaceful%20sunset%20spots%20for%20couples&lat=19.076&lon=72.8777&radius_km=25
GET /api/search?q=beautiful%20gardens&city=Jaipur&radius_km=25
```

The response includes `results`, location mode, radius, distance, score, available logistics, tags, local tips, and the nearest indexed itinerary candidates. `/docs` exposes the interactive FastAPI API documentation.

## Discovery UI and Google Places

The home page includes a curated discovery catalogue spanning tourist sites, heritage, nature, cafes, and restaurants across India. The catalogue is available without API credentials. Its fallback photos are illustrative and its sample review previews/ratings are labelled; verify local facts and replace sample data before presenting it as verified information. Visitor-submitted reviews and favourites are stored in that visitor's browser `localStorage` only.

Destination cards without a provider photo now look up an image from Wikimedia Commons through `/api/discovery/free-photo`. This requires no API key; results include a source link, author, and license link for attribution. Commons coverage varies, so destinations without a suitable free image keep the illustrative fallback photo. Check each file's license and attribution terms before commercial reuse.

For live Google Places API (New) Text Search, Place Details, photos, opening hours, and provider reviews:

1. Enable **Places API (New)** and billing for your Google Cloud project.
2. Copy `.env.example` to `.env` if needed and set `GOOGLE_PLACES_API_KEY` to your server-side key. The key is read only by FastAPI; it is not embedded in page JavaScript.
3. Restrict the key to the Places API and your server environment, then restart Uvicorn.

The UI calls `GET /api/discovery/live`; details and photo resources are proxied through `/api/discovery/place/{place_id}` and `/api/discovery/photo`. Google Places content is fetched for live user requests and is not saved into the local directory. Review/photo availability depends on the provider response and API access/billing.

### Mappls place search

The discovery search can also query Mappls Text Search for Indian places. Create an app in the [Mappls API Console](https://auth.mappls.com/console/), enable Text Search, and set `MAPPLS_API_KEY` in `.env` to the static key from the app's credentials. The key is read only by FastAPI and is never sent to browser JavaScript. Restart Uvicorn after adding it. Mappls results are live only and are not saved to the local destination database; cards display Mappls attribution. The provider may restrict access or response fields based on the selected account/API plan.

## Destination specialties and budget planner

The place-details modal includes a tabbed specialty guide for Jaipur, Goa, Munnar, and Varanasi. Other destinations receive general India travel guidance rather than invented city-specific claims. Structured starter content lives in `static/travel-experiences.js`; its shape is documented by `static/travel-experiences.schema.json`.

The **Plan on a budget** section is a client-side INR starter planner in `static/budget-planner.js`. It recalculates for destination, origin, budget, trip length, group size, travel style, and the cheaper-stay toggle. It reserves 10% as an emergency buffer, shows rupee allocations and percentages, keeps each day's itinerary within the calculated daily cap, and supports copy/download. Origin-to-destination transport values are rough saver-fare estimates for supported Indian cities; confirm all prices locally before booking. These features need no AI key or paid API.

## Famous places directory

The **Famous & Tourist Places** section includes destinations in Madhya Pradesh, Rajasthan, Uttar Pradesh, Goa, Delhi, Maharashtra, Gujarat, Kerala, Jharkhand, and Karnataka. Its structured records are in `static/famous-destinations.js`; state tabs are generated from the dataset, with category filters, responsive cards, and the detail/gallery modal in `static/famous-places.js` and `static/famous-places.css`. New destination links point to the relevant state or district tourism portal. Cards request freely licensed photos and attribution from Wikimedia Commons through `/api/discovery/free-photos`. Each entry keeps an `imageUrl` field for a hosted replacement and an `imageFallbackUrl` for when Commons has no suitable photo. Entry fees, hours, permits, and seasonal access can change, so the UI directs visitors to verify the current official information.

The **Gemini travel assistant** is available in the Discover section. Set `GEMINI_API_KEY` in `.env`; the key stays server-side and powers `POST /api/ai/travel-assistant` using Gemini 3.8 Flash. Conversation turns are held in the browser memory only and are not stored by this app. Responses are capped and the endpoint limits each IP to 10 requests per minute. Restart Uvicorn after changing `.env`.
