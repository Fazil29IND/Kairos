# Safe Remote Access Guide (Optional LAN / Event Mode)

By default, Kairos binds strictly to `127.0.0.1:3001` with **no authentication**. Never expose an unauthenticated port directly to the public internet.

## Recommended Options for Multi-Judge / Remote Review

1. **Private Mesh VPN (Safest — Recommended):**
   - Put organizers and judges on **Tailscale** or **WireGuard**.
   - Keep `KAIROS_HOST=127.0.0.1` and share access only through the private VPN ACL.
2. **HTTPS Reverse Proxy (Caddy / nginx) + Local Auth:**
   - Enable persistent RBAC sessions via `src/storage/local_store.py` (scrypt-hashed passphrases, `HttpOnly; SameSite=Strict` cookies, CSRF tokens).
   - Terminate TLS at the reverse proxy and restrict CORS (`ALLOWED_ORIGIN=https://your-exact-host`).
   - Apply rate limiting on `/api/llm/*` and keep `KAIROS_ALLOW_EXTERNAL_API=0` unless real submission data is approved for external providers.
3. **External Audit Anchoring:**
   - After every scoring run, export a detached chain-head receipt to an **external** read-only drive or remote backup using:
     ```sh
     python -B tools/anchor_audit.py runs/<run-dir> --output /path/to/external/anchor.json
     ```
   - Optional HMAC signing: set `KAIROS_ANCHOR_KEY` in your shell environment (never in Git).
