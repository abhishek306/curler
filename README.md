# ⚡ Curler

A lightweight, developer-focused HTTP client built for teams that live in the terminal. Curler is designed around the curl mental model — if you can write a curl command, you already know how to use it.

---

## Why Curler?

Most API clients ask you to learn their own abstractions. Curler starts from curl — the tool every developer already knows — and adds just enough UI to make it productive for repeated, chained API workflows.

| | Curler | Postman | Insomnia |
|---|---|---|---|
| Import directly from a curl command | ✅ Full parser (flags, headers, body, `--resolve`, `-k`) | ✅ Basic | ✅ Basic |
| Export any request as a curl command | ✅ | ✅ | ✅ |
| `--resolve` (route hostname to IP) | ✅ Native | ❌ | ❌ |
| File-based state (commit to git) | ✅ Single JSON file | ❌ Cloud or binary | ❌ |
| Auto token chaining across requests | ✅ Extractor system | ✅ Scripts required | ✅ Scripts required |
| Collection runner with full response capture | ✅ | ✅ Paid tier | ✅ |
| Export run report as HTML | ✅ Zero-dependency file | ❌ | ❌ |
| Int64 precision (no float64 rounding) | ✅ | ❌ Silently rounds | ❌ Silently rounds |
| Collapsible JSON tree view | ✅ | ✅ | ✅ |
| Open source / self-hosted | ✅ | ❌ | Partial |

---

## Features

### Import & Export curl
Paste any curl command — including multi-line with `\` continuations — and Curler parses it into a full request. Every flag is supported: `-X`, `-H`, `-d`, `--data-raw`, `--data-binary`, `--data-urlencode`, `-b`, `-u`, `--oauth2-bearer`, `--resolve`, `-L`, `-k`, `-m`, `-G`, `-A`, `-e`, `-I`.

The parser also detects common mistakes, e.g. `http://host:443` (HTTP on a TLS port) and warns you automatically.

Any request can be copied back as a shell-ready curl command via the **⊙ Copy as cURL** button.

### `--resolve` Support
Route a hostname to a specific IP without touching DNS — exactly like curl's `--resolve` flag:

```
host: api.example.com
port: 443
address: 10.0.0.5
```

Curler connects to `10.0.0.5` but sends `Host: api.example.com` and negotiates TLS with the correct SNI, so certificates validate normally. Useful for testing individual nodes in a load-balanced cluster.

### Environment Variables
Define environments (QA, Staging, Production) with key-value variables. Use `{{VAR}}` placeholders anywhere in a request — URL, headers, body. Switch environments with a single dropdown.

### Extractor System — Automatic Token Chaining
Set up extractors on any request (e.g. your login endpoint) to automatically capture values from the response and save them into the active environment:

| Source | Example |
|---|---|
| Response Header | `Authorization` |
| Response Header (Regex) | `set-cookie:::XSRF-TOKEN=([^;]+)` |
| Response Cookie | `XSRF-TOKEN-QA` |
| JSON Body (dot path) | `$.data.access_token` |
| Body (Regex) | `"token":"([^"]+)"` |

After the request runs, `{{ACCESS_TOKEN}}` is immediately available in all subsequent requests — no scripts, no manual copy-paste.

Curler parses every `Set-Cookie` header independently using Python's `SimpleCookie`, so cookies with domain restrictions that httpx's cookie jar would filter out are still captured correctly.

### Collection Runner
Run all requests in a collection sequentially with one click:
- Select/deselect individual requests
- Extractors fire between requests so tokens flow automatically (login → API call → API call)
- Live status per request (HTTP status code, timing)
- Stop mid-run at any time
- **Export run results** as a shareable JSON or self-contained HTML report — open the HTML in any browser, no server needed

### Int64 Precision
JavaScript's `JSON.parse` silently rounds integers larger than 2^53. Curler detects 16+ digit integers in response bodies and preserves them as strings before parsing, so IDs used in URLs and extracted into environment variables are never corrupted.

### Collapsible JSON Tree View
Response bodies are rendered as an interactive tree. Objects and arrays are collapsible with a ▶/▼ toggle. Collapsed nodes show an inline summary (`{ 5 keys }`, `[ 12 items ]`). Large integers are displayed without quotes and without rounding. Switch to Raw mode for plain text.

### SSL Toggle
The 🔒/🔓 button in the URL bar toggles SSL verification (equivalent to curl's `-k`). A warning is shown in the Settings tab when verification is disabled.

### File-Based State — Git-Friendly
All collections and environments are stored in a single `backend/curler_data.json` file. Commit it to your repository to share the entire workspace with your team — no accounts, no cloud sync, no binary formats.

---

## Getting Started

### Prerequisites
- Python 3.9+
- Node.js 18+

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/curler.git
cd curler

# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

### Running

```bash
# From the project root — starts both servers
./start.sh
```

Or manually:

```bash
# Terminal 1 — backend (port 8000)
cd backend && .venv/bin/uvicorn main:app --reload --port 8000

# Terminal 2 — frontend (port 5173)
cd frontend && npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

---

## Tech Stack

| Layer | Stack |
|---|---|
| Backend | Python 3.9, FastAPI, httpx (async), uvicorn |
| Frontend | React 18, TypeScript 5, Vite 5 |
| State | `curler_data.json` — plain JSON, committed to git |
| Styling | Plain CSS (no framework) |

---

## Project Structure

```
curler/
├── backend/
│   ├── main.py              # FastAPI server — execute, CORS, state persistence
│   ├── curler_data.json     # All collections + environments (commit this)
│   └── .venv/
├── frontend/
│   └── src/
│       ├── api.ts           # HTTP execution, interpolation, extractors, safeJsonParse
│       ├── storage.ts       # Load/save state via backend API
│       ├── types.ts         # TypeScript types
│       ├── App.tsx          # Root state, collection/env management
│       └── components/
│           ├── Sidebar.tsx          # Collections + requests tree
│           ├── RequestPanel.tsx     # URL bar, tabs, SSL toggle, copy-as-curl
│           ├── ResponsePanel.tsx    # Status, body/headers/cookies tabs
│           ├── JsonTree.tsx         # Collapsible JSON renderer
│           ├── ExtractorEditor.tsx  # Extractor configuration UI
│           ├── CollectionRunner.tsx # Sequential runner with export
│           ├── ImportCurl.tsx       # Curl import modal
│           └── EnvManager.tsx       # Environment editor
└── start.sh
```

---

## Sharing Run Reports

After running a collection, click **⬇ HTML** to download a self-contained report. Send it to a teammate via email or Slack — it opens in any browser with full request details, response headers, bodies, and extracted variables, styled and readable with no setup required.

The **⬇ JSON** export gives the same data in machine-readable form, useful for CI pipelines or automated diffing.

---

## Keyboard Shortcuts

| Action | Shortcut |
|---|---|
| Rename collection or request | Double-click the name |
| Confirm rename | Enter |
| Cancel rename | Escape |
