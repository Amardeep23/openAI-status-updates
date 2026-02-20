# open-ai-live-update

Track status-page updates (e.g. OpenAI, Claude) via RSS. Two **independent services** talk only through Redis:

| Service | Role | Scale independently |
|--------|------|----------------------|
| **poller** | Fetches RSS feeds and pushes **only new/updated** items to Redis queues | Add more feeds or more poller instances |
| **worker** | Consumes from Redis and processes events with per-source handlers (log, Slack, etc.) | Add more queues or more worker processes/threads |

The poller is **efficient**: it uses **conditional GET** (If-None-Match / If-Modified-Since) so unchanged feeds return 304 and no body is read or parsed. It also keeps a **Redis “seen” set** per feed so only items that haven’t been pushed before are sent to the queue—no duplicate floods.

**Why this approach?** Alternatives we considered:

- **Slack / Email** – Great for notifications but not as a *source* of status data. Status pages expose RSS (and sometimes webhooks). We need to *ingest* from RSS first; then the worker can forward to Slack or email if you add those handlers.
- **RSS + polling** – Status pages rarely offer push (webhooks). So we poll RSS. To keep it efficient we use conditional GET and per-item deduplication so we only push and process real changes.

**Scaling:** You can scale in three independent dimensions:

1. **More feeds** – Add more entries to the poller config (and new poller classes if needed). One poller process can handle many feeds by looping over them.
2. **More poller instances** – Run multiple poller processes (e.g. on different hosts) if you have many feeds and one loop is not enough; use a single Redis so “seen” state is shared and you still avoid duplicates.
3. **More workers** – Run more worker processes or increase per-queue concurrency in the worker config. Workers are stateless consumers; Redis list semantics allow multiple consumers to share the work.

So: **ingestion (poller)** and **processing (worker)** are independent. The poller can grow to hundreds of feeds; the worker can scale to handle the throughput. Each side only needs to agree on Redis and the queue key/JSON shape.

---

## Architecture

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                      Redis                              │
                    │  Lists: rss:openai_status, rss:claude_status, ...       │
                    │  Sets:  seen:rss:openai_status (per-feed dedup)          │
                    └───────────────┬─────────────────────▲───────────────────┘
                                    │ push                 │ pop
                                    │ (only new items)     │ (per queue_key)
        ┌───────────────────────────┴───────────┐         │
        │              poller/                    │         │
        │  • Conditional GET (304 = skip parse)  │         │
        │  • Per-feed "seen" set → no duplicates  │         │
        │  • One list per queue_key              │         │
        └───────────────────────────────────────┘         │
                                                          │
        ┌─────────────────────────────────────────────────┴───┐
        │                    worker/                           │
        │  • Block on Redis list per queue_key                 │
        │  • Handler per source (openai, claude, console)      │
        │  • Concurrency per queue (e.g. 3 for OpenAI, 2 Claude)│
        └─────────────────────────────────────────────────────┘
```

**Data flow:** Poller fetches RSS → diff (conditional GET + seen set) → push new items to Redis list. Worker pops from list → dispatch to handler → log (or Slack, email, etc.). No shared code; only Redis and agreed queue keys + JSON payload shape.

---

## File structure

```
open-ai-live-update/
├── README.md
├── poller/
│   ├── run.py              # Entrypoint: load config, run pollers in a loop
│   ├── config_loader.py    # Load pollers.yaml
│   ├── base.py             # BasePoller (abstract)
│   ├── openai_status.py    # OpenAI status RSS poller (conditional GET, seen set)
│   ├── payloads.py         # StatusEvent dataclass
│   ├── queue_client.py     # Push to Redis list
│   ├── redis_client.py     # Redis connection
│   ├── config/
│   │   └── pollers.yaml    # redis_url, pollers (feed_url, queue_key, interval)
│   └── tests/
│       ├── conftest.py
│       ├── test_openai_status.py
│       ├── test_payloads.py
│       └── test_queue.py
└── worker/
    ├── run.py              # Entrypoint: start consumer threads per queue_key
    ├── config_loader.py    # Load workers.yaml
    ├── base.py             # BaseWorker (_log_readable, _strip_html, seen_log)
    ├── openai.py           # OpenAI handler (readable log block)
    ├── claude.py           # Claude handler (readable log block)
    ├── console.py          # Console handler (optional)
    ├── consumer.py         # Loop: pop from Redis → handler.handle(payload)
    ├── queue_client.py    # Pop from Redis list
    ├── redis_client.py    # Redis connection
    ├── __init__.py        # REGISTRY of handler name → class
    ├── config/
    │   └── workers.yaml   # redis_url, workers (queue_key, concurrency, handler)
    └── tests/
        ├── conftest.py
        ├── test_openai.py
        └── test_queue.py
```

No shared code between `poller/` and `worker/`; each has its own dependencies and config.

---

## Prerequisites

- **Python** 3.9+
- **Redis** (e.g. `redis-server` on localhost, or a remote instance)

---

## Setup (step-by-step)

### 1. Start Redis

If you use Redis locally:

```bash
redis-server
```

If Redis is already running elsewhere, note the URL (e.g. `redis://host:6379`) for the next steps.

### 2. Install and configure the poller

```bash
cd poller
python3 -m pip install -r requirements.txt
```

Optional: set Redis URL (default is `redis://localhost:6379`):

```bash
export REDIS_URL=redis://your-host:6379
```

Edit `poller/config/pollers.yaml` to add or change feeds, queue keys, and poll intervals.

### 3. Install and configure the worker

In a **separate terminal** (or same after finishing poller setup):

```bash
cd worker
python3 -m pip install -r requirements.txt
```

Optional: set Redis URL if not using localhost:

```bash
export REDIS_URL=redis://your-host:6379
```

Edit `worker/config/workers.yaml` to set queue keys, concurrency, and handler names. Queue keys must match what the poller pushes (e.g. `rss:openai_status`).

---

## How to run

Run from **inside** each folder. Order does not matter: worker blocks until messages exist; poller will push when it sees new items.

**Terminal 1 – start poller** (fetches RSS, pushes only new/updated items):

```bash
cd poller
python3 run.py
```

**Terminal 2 – start worker** (consumes from Redis, logs per handler):

```bash
cd worker
python3 run.py
```

- **Poller:** Runs forever; each configured feed is polled on its `poll_interval_seconds`, then the process sleeps. Uses conditional GET and “seen” set so only new items are pushed.
- **Worker:** Runs forever; one or more threads per queue key block on Redis and call the configured handler (e.g. `openai`, `claude`) for each message. Output is human-readable blocks (title, status, affected components, link).

---

## Configuration

**Poller** – `poller/config/pollers.yaml`:

- `redis_url`: Redis connection URL.
- `pollers`: Map of poller name → `enabled`, `feed_url`, `queue_key`, `poll_interval_seconds`, optional `source`. Add entries and register new poller classes in `poller/run.py` (REGISTRY).

**Worker** – `worker/config/workers.yaml`:

- `redis_url`: Redis connection URL.
- `workers`: List of `queue_key`, `concurrency`, `handler`. Each entry runs `concurrency` consumer threads for that key using the given handler (e.g. `openai`, `claude`, `console`). Add handlers in `worker/` and register them in `worker/__init__.py` (REGISTRY).

Queue keys must match: poller pushes to e.g. `rss:openai_status`; worker must have an entry with that `queue_key` to consume it.

---

## Tests

Run tests from **inside** each folder so path and imports resolve correctly:

```bash
cd poller
python3 -m pytest tests -v

cd worker
python3 -m pytest tests -v
```

---

## Scaling summary

| Dimension | How | Notes |
|-----------|-----|--------|
| **More status pages** | Add entries to `pollers.yaml` and poller REGISTRY | One poller process can drive many feeds |
| **More poller capacity** | Run multiple poller instances (e.g. more hosts) | Share one Redis; “seen” state stays consistent, no duplicate pushes |
| **More processing capacity** | Increase `concurrency` per queue or run more worker processes | Workers are stateless; Redis list supports multiple consumers |

The **processor (worker)** is independent of the **ingestion (poller)**: you can scale either side without changing the other, as long as queue keys and payload shape stay agreed.
