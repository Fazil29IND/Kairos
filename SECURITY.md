# Security Policy

## Scope & Threat Model
Kairos treats **all hackathon submissions** (PDF decks, audio recordings, transcripts, READMEs, repos) and **all LLM outputs** as untrusted input.

- **Default mode (`replay`):** Zero outbound network calls, zero secrets required.
- **Localhost binding:** Binds strictly to `127.0.0.1:3001` by default, with `Host`/`Origin` loopback validation on `/api/llm/*`.
- **Cloud API mode:** Opt-in only (`KAIROS_ALLOW_EXTERNAL_API=1`). Keys stay server-side in `.env.local` (gitignored), redacted from errors/logs, sent only via HTTPS headers, with HTTP redirects disabled.
- **SSRF defense:** `LOCAL_LLM_BASE_URL` strictly allows `http://` on `127.0.0.1`, `localhost`, or `[::1]`, rejects embedded credentials/queries/fragments, and disables redirects.
- **Injection screening limitations:** Both `v1` (Tier 1) and opt-in `v2` (`src/security/injection_v2.py`) are **defense-in-depth** layers — they do not guarantee immunity against novel adversarial prompts or visual/PDF attacks. Production event use requires external sandboxing and an authoritative WS5 scanner (`KAIROS_WS5_SCANNER_CMD`).
- **Local persistence (`src/storage/`):** Opt-in SQLite WAL mode with `scrypt`-hashed credentials and `HttpOnly`-ready session tokens. Do not expose Kairos publicly on the internet without an authenticated HTTPS reverse proxy or VPN (see [docs/Remote_Access.md](docs/Remote_Access.md)).

## Reporting a Vulnerability
Do **not** post secrets, private submissions, real ballots, or exploit payloads in public Issues or Pull Requests. Report privately via GitHub **Private Vulnerability Reporting** under repository **Settings → Code security**.
