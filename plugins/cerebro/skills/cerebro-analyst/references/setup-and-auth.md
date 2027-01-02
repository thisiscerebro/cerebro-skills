# Setup & Service Account Authentication

## 1. Install the `cerebro` CLI Binary

The CLI ships as a standalone static binary (`cerebro` / `cerebro.exe`) with embedded DuckDB `v2.0.1` (`2.0 LTS`) across macOS, Linux, and Windows (`amd64` / `arm64`). Both `cerebro mcp serve` and the Python/Node SDKs depend on it.

### macOS / Linux

```bash
curl -fsSL https://resources.cerebro.crafthomelab.com/cli/install.sh | sh
```

### Windows (PowerShell)

```powershell
irm https://resources.cerebro.crafthomelab.com/cli/install.ps1 | iex
```

Verify installation and runtime environment (DuckDB extensions, TLS, IAM reachability, R2 STS, local cache permissions):

```bash
cerebro --version
cerebro doctor
```

Make sure `~/.cerebro/bin` is on `PATH` (or set `CEREBRO_BIN`).

### One-Command Upgrade (`cerebro upgrade`) & Auto-Update

Once `cerebro` (`>=0.3.1`) is installed, `cerebro auth status` and `cerebro doctor` check `cli/latest.json` on a non-blocking 24-hour cache (`updateAvailable`), and a single command upgrades both the CLI binary (SHA-256 verified atomic swap) and any installed Claude Code / Google Antigravity `cerebro` plugins:

```bash
cerebro upgrade --check   # Inspect CLI + installed agent plugin versions without modifying files
cerebro upgrade           # Atomically upgrade CLI binary + installed Claude Code / Antigravity plugins
```

- **Claude Code startup auto-update (1-time toggle)**: Run `/plugin` → **Marketplaces** → select `cerebro-skills` → enable **Auto-update** (or set `"autoUpdate": true` on the `cerebro-skills` marketplace entry in `~/.claude/settings.json`).

## 2. Service Account (SA) Only Policy

Cerebro CLI, local MCP, and SDKs strictly require **Service Account execution tokens**:

- Allowed:
  - `cgsa_...`: Static SA API key (label-scoped, max 20 active keys per SA)
  - `cgao_...` (+ `cgrt_...`): SA OAuth 2.1 PKCE access token + rotating refresh token
- Rejected (`403 SERVICE_ACCOUNT_REQUIRED`, Exit `3`):
  - `cgat_...`: Human user management token
  - `cgst_...`: Console SA read-only session token

Recommended isolation: create one Agent (Service Account) per team, collaborator, or automated agent role (`1 SA = 1 role`) in the Cerebro Console (`https://console.cerebro.crafthomelab.com` → `Agents & Keys`), granting only the required dataset, source, insight, and kit policies (plus external Provider Keys). Effective permissions are always `(SA policy ∩ owner policy) ∩ X-Cerebro-Domains`.

## 3. Interactive Developer Login (OS Keychain)

For laptops and local IDE agents (macOS Keychain, Windows Credential Manager, Linux Secret Service):

```bash
# Recommended: OAuth 2.1 PKCE (127.0.0.1 loopback callback; authenticate with SA ID + SA password)
cerebro login

# Alternative: store a static SA API key without exposing it in shell history or argv
printf '%s' "$SA_KEY" | cerebro login --api-key-stdin
```

Set up a workspace profile with domain pinning (further restricts scope via `X-Cerebro-Domains`):

```bash
cerebro auth profile create analyst --domains <domain1,domain2> --use
cerebro auth status
```

## 4. Headless / Container / Remote Agent Auth

For CI, Docker, or remote sandboxes without a browser or OS Keychain:

```bash
export CEREBRO_API_KEY="cgsa_..."
export CEREBRO_HOME="/data/cerebro"   # Optional: mount persistent volume for ~/.cerebro/cache
```

If file persistence is explicitly needed in headless Linux environments, `--store file` stores credentials in `~/.cerebro/credentials.json` with `0600` (or NTFS ACL) permissions.

## 5. Credential Resolution Priority

1. SDK `connect(api_key=...)` / `connect({ apiKey })` (forwarded to `sdk-serve` via env, never argv)
2. `CEREBRO_API_KEY` environment variable
3. OS Keychain (`service: "cerebro-cli"`)
4. `~/.cerebro/credentials.json` (`0600` fallback)

## 6. Security Prohibitions

- Never pass a raw key via `--api-key cgsa_...` (visible in `ps`). Use `--api-key-stdin` or `CEREBRO_API_KEY`.
- Never echo, log, commit, or paste `cgsa_`, `cgao_`, `cgrt_`, or STS `sessionToken` strings.
- Short-lived 15-minute R2 STS tokens stay strictly in process memory and are automatically refreshed on expiry.
