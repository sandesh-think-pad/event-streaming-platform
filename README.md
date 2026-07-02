# event-streaming-platform

A small, self-contained event streaming platform that simulates health
devices (heart rate monitors, pulse oximeters, thermometers, blood pressure
cuffs, glucose monitors, step counters), streams their readings through
**Apache Kafka**, classifies each reading's severity, and displays it live
in a web dashboard.

```
 ┌────────────┐        ┌───────────────┐        ┌───────────────────────┐
 │  producer  │──JSON─▶│     Kafka     │──JSON─▶│       consumer         │
 │ (simulator)│  events │ (single broker,│ events │ (classify + store +   │
 │            │         │  KRaft mode)   │        │  Flask dashboard)     │
 └────────────┘        └───────────────┘        └───────────┬───────────┘
                          topic:                              │ HTTP
                          health-device-events                ▼
                                                     browser dashboard (poll)
```

## Contents

- [How it works](#how-it-works)
- [Project layout](#project-layout)
- [Quickstart (Docker Compose)](#quickstart-docker-compose)
- [Using the dashboard](#using-the-dashboard)
- [Data model](#data-model)
- [Severity classification](#severity-classification)
- [Configuration](#configuration)
- [Running locally without Docker](#running-locally-without-docker)
- [Running the tests](#running-the-tests)
- [Troubleshooting](#troubleshooting)
- [Extending the platform](#extending-the-platform)

## How it works

**Producer** (`producer/`) simulates a fleet of virtual patients, each
wearing one of every supported device type. On an interval, it picks a
random device, generates a plausible reading (occasionally an out-of-range
one, so the pipeline has something to flag), and publishes it as a JSON
message to the `health-device-events` Kafka topic, keyed by `device_id` so
all readings for one device land on the same partition and stay ordered.

**Kafka** runs as a single broker in KRaft mode (`confluentinc/cp-kafka`) —
no ZooKeeper required. Topics are auto-created on first publish.

**Consumer** (`consumer/`) runs a background thread that subscribes to the
topic, classifies each reading's severity (`normal` / `warning` /
`critical`) against clinically-inspired threshold bands, and stores it in a
thread-safe in-memory store (the latest reading per device, plus a rolling
log of recent events). The same process also runs a Flask web app that
serves a dashboard reading from that store.

**Dashboard** — a single HTML page that polls three JSON endpoints
(`/api/latest`, `/api/events`, `/api/stats`) every 2 seconds and renders:
a per-device card grid (colour-coded by severity), a live scrolling event
log, and aggregate counts.

## Project layout

```
event-streaming-platform/
├── common/                  # Shared, importable code (no service-specific logic)
│   ├── models.py             # HealthEvent dataclass, DeviceType/MetricType enums
│   └── config.py             # Env-driven configuration
├── producer/
│   ├── simulator.py          # Virtual device fleet + reading generation
│   ├── main.py                # Kafka connection + publish loop
│   ├── requirements.txt
│   └── Dockerfile
├── consumer/
│   ├── processing.py         # Severity classification (the "processing" step)
│   ├── store.py               # Thread-safe in-memory store
│   ├── kafka_worker.py       # Background Kafka consumer thread
│   ├── app.py                  # Flask app + JSON API
│   ├── main.py                 # Wires worker + Flask together
│   ├── templates/index.html
│   ├── static/{style.css,app.js}
│   ├── requirements.txt
│   └── Dockerfile
├── tests/                    # pytest suite (see below), no live Kafka needed
├── docker-compose.yml        # kafka + producer + consumer
├── requirements-dev.txt      # deps for running tests locally
└── pytest.ini
```

## Quickstart (Docker Compose)

Prerequisites: Docker Desktop (or an equivalent Docker Engine + Compose v2).

```bash
docker compose up --build
```

This starts three services:

| Service    | Description                                   | Exposed port    |
|------------|------------------------------------------------|------------------|
| `kafka`    | Single-broker Kafka (KRaft mode)               | `9092`           |
| `producer` | Simulates health devices, publishes to Kafka   | —                |
| `consumer` | Consumes, classifies, and serves the dashboard | `5001` → 5000    |

Once `producer` and `consumer` report as running (Kafka must pass its
healthcheck first, which takes ~15-20s), open:

```
http://localhost:5001
```

You should see device cards appear and update every couple of seconds, and
an event log scrolling underneath as new readings arrive.

Stop everything with:

```bash
docker compose down          # stop and remove containers
docker compose down -v       # also remove the Kafka data volume
```

> **Note:** the dashboard is published on host port **5001** (mapped to
> container port 5000) because port 5000 is commonly occupied locally (e.g.
> by macOS AirPlay Receiver). Change the left-hand side of the `ports:`
> mapping for the `consumer` service in `docker-compose.yml` if you'd like a
> different host port.

## Using the dashboard

- **Latest Readings** — one card per device, showing its most recent value,
  grouped implicitly by patient and sorted by patient/device type. The left
  border and severity tag are colour-coded: green (`normal`), amber
  (`warning`), red (`critical`).
- **Live Event Log** — the last 50 events received, newest first, so you can
  watch the raw stream of readings as they're consumed.
- **Header stats** — running totals of devices seen, total events consumed,
  and a breakdown by severity.

The page polls `/api/latest`, `/api/events`, and `/api/stats` every 2
seconds with `fetch`; there's no WebSocket/SSE layer, which keeps the
front end dependency-free and easy to reason about.

## Data model

Every event on the `health-device-events` topic is a JSON object matching
`common.models.HealthEvent`:

```json
{
  "event_id": "2936ab88-9f42-46c6-b0a0-0230801aa05f",
  "patient_id": "patient-001",
  "device_id": "heart_rate_monitor-patient-001",
  "device_type": "heart_rate_monitor",
  "metric_type": "heart_rate",
  "value": 61.0,
  "unit": "bpm",
  "timestamp": 1782993237.81
}
```

`value` is a plain number for most metrics, except `blood_pressure`, where
it's an object: `{"systolic": 118, "diastolic": 76}`.

| Device type            | Metric             | Unit   | Value shape                          |
|-------------------------|---------------------|--------|----------------------------------------|
| `heart_rate_monitor`    | `heart_rate`        | bpm    | number                                 |
| `pulse_oximeter`        | `spo2`               | %      | number                                 |
| `thermometer`           | `body_temperature`  | C      | number                                 |
| `blood_pressure_cuff`   | `blood_pressure`    | mmHg   | `{systolic, diastolic}`               |
| `glucose_monitor`       | `glucose_level`     | mg/dL  | number                                 |
| `step_counter`          | `step_count`        | steps  | integer (steps since last report)     |

The consumer adds one field before storing/serving an event: `severity`
(`normal` / `warning` / `critical`).

## Severity classification

Classification (`consumer/processing.py`) uses simple threshold bands per
metric. These are illustrative, not medical advice:

| Metric              | Critical           | Warning              | Normal        |
|----------------------|---------------------|------------------------|----------------|
| Heart rate (bpm)     | ≤50 or ≥130         | ≤60 or ≥100            | 61-99          |
| SpO2 (%)             | ≤90                 | ≤95                    | >95            |
| Body temp (C)        | ≤35.5 or ≥38.0      | ≤36.1 or ≥37.2         | 36.2-37.1      |
| Blood pressure       | systolic ≥140/<90, diastolic ≥90/<60 | systolic ≥120, diastolic ≥80 | below warning bounds |
| Glucose (mg/dL)      | ≤60 or ≥180         | ≤70 or ≥140            | 71-139         |
| Step count           | —                   | —                       | always normal  |

## Configuration

All configuration is via environment variables (see `common/config.py`),
already wired up in `docker-compose.yml`:

| Variable                    | Default                   | Used by            | Description                                      |
|-------------------------------|-----------------------------|----------------------|----------------------------------------------------|
| `KAFKA_BOOTSTRAP_SERVERS`   | `localhost:9092`           | producer, consumer | Kafka broker address                              |
| `KAFKA_TOPIC`               | `health-device-events`     | producer, consumer | Topic name                                        |
| `KAFKA_CONSUMER_GROUP`      | `health-dashboard`         | consumer            | Consumer group id                                 |
| `KAFKA_API_VERSION`         | `2,5,0`                    | producer, consumer | Pinned Kafka protocol version (see Troubleshooting)|
| `NUM_PATIENTS`               | `5`                          | producer            | Number of simulated patients (× 6 devices each)  |
| `PRODUCER_INTERVAL_SECONDS` | `1.5`                       | producer            | Seconds between simulated readings                |
| `ANOMALY_PROBABILITY`       | `0.08`                      | producer            | Chance a reading is generated out-of-range        |
| `FLASK_PORT`                 | `5000`                       | consumer            | Port the dashboard listens on inside the container|

## Running locally without Docker

You can run Kafka in Docker but the producer/consumer as plain Python
processes — handy for debugging with breakpoints.

```bash
# 1. Start just Kafka
docker compose up -d kafka

# 2. Create and activate a virtualenv, install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# 3. In one terminal, run the producer
KAFKA_BOOTSTRAP_SERVERS=localhost:9092 python -m producer.main

# 4. In another terminal, run the consumer + dashboard
KAFKA_BOOTSTRAP_SERVERS=localhost:9092 python -m consumer.main
```

Then open `http://localhost:5000`.

## Running the tests

The test suite mocks the Kafka client entirely (via `unittest.mock`), so it
runs without a live broker and completes in well under a second.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

What's covered:

- `tests/test_models.py` — `HealthEvent` construction and dict round-tripping
- `tests/test_simulator.py` — fleet composition, value ranges, forced anomalies
- `tests/test_processing.py` — severity classification for every metric/edge case
- `tests/test_store.py` — the thread-safe in-memory store's behavior
- `tests/test_app.py` — Flask routes via the test client
- `tests/test_kafka_worker.py` — the consumer thread's message handling (Kafka client mocked)
- `tests/test_producer_main.py` — producer's broker-connect retry logic

## Troubleshooting

- **`docker compose up` fails to bind port 5000/5001** — something else on
  your machine is already using it (on macOS this is often AirPlay
  Receiver, under System Settings → General → AirDrop & Handoff). Either
  free the port or change the host-side port in `docker-compose.yml`.
- **Producer/consumer restart in a loop right after `kafka` starts** — Kafka
  takes ~15-20s to become healthy; both services retry their connection for
  up to a minute (30 retries × 2s) before giving up, so a couple of restarts
  while Kafka warms up is expected the very first time a volume is created.
- **`kafka-python`/Kafka version mismatches** — this project uses
  `kafka-python-ng` (a maintained fork of `kafka-python`) rather than the
  original `kafka-python` package, because the original does not import
  under Python 3.12+ (a vendored `six` shim breaks) and can hang while
  auto-probing API versions against modern (3.x) Kafka brokers. Both
  services also pin `KAFKA_API_VERSION` explicitly to skip that
  auto-probing step entirely.
- **Dashboard shows no data** — check `docker compose logs producer` and
  `docker compose logs consumer`; confirm both connected to Kafka
  successfully and that the producer is logging `sent ...` lines.

## Extending the platform

Ideas if you want to take this further:

- Swap the in-memory store for Redis or a database so the dashboard
  survives a consumer restart and can scale to multiple consumer replicas.
- Add a second consumer group that persists raw events to long-term storage
  (e.g. S3/Parquet) for offline analytics, separate from the live dashboard.
- Push updates to the browser over Server-Sent Events or WebSockets instead
  of polling.
- Add alerting (e.g. publish `critical` events to a separate topic and wire
  up a notifier).
