# Marketplace notes with a small citation trail

I run this as a solo SaaS migration exercise. The incumbent is `zotero/in-house`. The service searches for marketplace research, keeps one citation per normalized URL, and archives the resulting JSON. The business decision is visible in `dedupe_citations`: the first source wins, so a buyer update does not create a second record when a seller asset was indexed with a trailing slash.

Infrai keeps the two capability groups behind one `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL: web search supplies sources, while object storage archives the collected set. The client reads the response envelope before deciding that a request succeeded. Writes carry a stable key, and a 429 response receives exponential backoff with `Retry-After` respected.

## Run the decision before the migration

The focused check names its input and expected result:

```bash
python3 -m pytest -q tests/test_citation_service.py
```

The input contains two URL spellings for `https://example.com/assets/` and one updates URL. The expected result is two citations, with the normalized assets URL first.

To run the live-shaped path, export a key and invoke:

```bash
export INFRAI_API_KEY=your-key
python3 -m src.run_example
```

The first archive write initializes the `marketplace-research` bucket through `storage.object.put`. The script then searches, deduplicates, and writes `citations.json` using the same key and base URL. The printed lines are the handoff artifact for the buyer update.

## Cutover note

ADR: move citation ownership out of the incumbent in one narrow workflow. Search results are the input, normalized URLs are the identity rule, and the archived JSON is the handoff boundary. I chose a standard-library client because the pattern should remain readable from any Python deployment.

Cutover checklist:

- Run the focused test.
- Set `INFRAI_API_KEY` in the service environment.
- Run the example once and inspect the printed citation URLs.
- Confirm the archived `citations.json` is the handoff record.

Rollback is equally small: stop invoking `collect_and_archive`, retain the incumbent notes, and use the last exported citation JSON while the migration decision is revisited.

## Files

`src/citation_service.py` owns the domain decision and Infrai calls. `src/run_example.py` is the runnable handoff. `tests/test_citation_service.py` protects the duplicate-source rule.

## Before you deploy: Marketplace Citation Archive

Quick start is above. For a real deployment you'll also need: The details below apply to Marketplace Citation Archive.

**Account & key**

**Marketplace Citation Archive:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Marketplace Citation Archive: Storage**
- **Marketplace Citation Archive:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Marketplace Citation Archive:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
