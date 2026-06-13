# Local Reels Transcription Pipeline

This repository packages the current local workflow used to capture reels or short-form videos, transcribe them with Whisper, and save transcripts into a Windows-accessible knowledge base.

The current implementation is a local workstation automation flow. It is useful now, but it is not yet a production service.

## V2 Product Platform Branch

The `v2-product-platform` branch adds a separate implementation of the planned product-ready base:

- FastAPI service with local API and minimal operator UI
- SQLite-backed metadata, jobs, transcript artifacts, chunks, reviews, and evaluations
- Background worker for ingestion, transcription, and indexing
- Legacy watch-folder scanning for `D:\reels`
- Transcript export back to `D:\reels\transcripts`
- URL ingestion through `yt-dlp`
- Local file ingestion for recordings already on disk
- Local-first Whisper transcription backend
- SQLite full-text transcript search
- Docker Compose packaging for API and worker containers

Start locally:

```bash
cp .env.example .env
docker compose up --build
```

Then open:

```text
http://localhost:8000
```

For local Python development:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
reels-api
```

Compatibility with the original local workflow:

```text
D:\reels
  -> worker scans /mnt/d/reels
  -> source/job rows are created in SQLite
  -> media is copied to managed raw storage
  -> Whisper writes artifacts under data/artifacts/<source_id>/
  -> artifacts are copied back to /mnt/d/reels/transcripts
  -> transcript text is chunked and indexed for search
```

## Current State

The implementation verified on June 13, 2026 includes:

- A polling watcher script that scans `D:\reels` from WSL at `/mnt/d/reels`
- Local transcription using `openai-whisper`
- Transcript export in `txt`, `srt`, `vtt`, `tsv`, and `json`
- A Linux-side working area at `/home/waigisteve/reels`
- A `systemd --user` unit for background execution
- Duplicate avoidance for `.avi` files when a matching `"(System sounds).wav"` exists
- Skipping of temporary files and `"(Input audio)"` recordings
- Copy-back of generated transcripts into `D:\reels\transcripts`

Observed evidence from the current environment:

- `82` processed marker files exist in `/home/waigisteve/reels/processed`
- `82` transcript `.txt` files exist in `D:\reels\transcripts`
- `161` source media files exist directly under `D:\reels`

## Workflow

1. Record or save reels and short videos into `D:\reels`
2. WSL exposes that folder as `/mnt/d/reels`
3. The watcher script scans for supported media files every 30 seconds
4. Each new file is copied into `/home/waigisteve/reels/incoming`
5. Whisper transcribes the copied file using the `small` model
6. Transcript outputs are written to `/home/waigisteve/reels/transcripts`
7. Generated transcript files are copied back into `D:\reels\transcripts`
8. A `.done` marker is created in `/home/waigisteve/reels/processed`

## What Is Automated

- Polling for new files in the Windows watch folder
- Filtering out temporary download artifacts
- Filtering out microphone capture files named `"(Input audio)"`
- Avoiding duplicate work when a system-sound WAV already exists for an AVI
- Transcription with a fixed Whisper model selection
- Generation of multiple transcript output formats
- Copying transcript outputs back to the Windows transcripts folder
- Re-scan and restart behavior through a user service definition

## What Is Not Automated

- Video acquisition from websites or apps
- Browser automation or screen recording orchestration
- Metadata extraction such as title, source URL, creator, topic, or tags
- Transcript quality review and correction
- Chunking, indexing, embedding, or search over the resulting knowledge base
- Monitoring, alerting, retry queues, or failure dashboards
- Packaging as a portable installer

## Repository Layout

This repository contains the documented and versioned assets for the current setup:

```text
.
├── README.md
├── docs/
│   └── implementation-status.md
├── scripts/
│   └── watch_transcribe.sh
└── service/
    └── reels-transcriber.service
```

The live runtime folders currently remain outside this repo:

```text
/home/waigisteve/reels/
├── incoming/
├── logs/
├── processed/
├── transcripts/
└── whisper-env/

D:\reels
├── *.avi / *.wav / other source media
└── transcripts/
```

## Dependencies

### Platform

- Windows 10 or 11
- WSL with Ubuntu
- A mounted Windows drive available as `/mnt/d`

### System Packages

Install the runtime dependencies inside WSL:

```bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv python3-pip
```

`ffmpeg` is required because Whisper relies on it to decode media inputs.

### Python Environment

The current implementation uses a dedicated virtual environment:

```bash
python3 -m venv /home/waigisteve/reels/whisper-env
source /home/waigisteve/reels/whisper-env/bin/activate
python -m pip install --upgrade pip
python -m pip install openai-whisper
```

## Installation

1. Clone this repository.
2. Create the Linux-side working folders:

```bash
mkdir -p /home/waigisteve/reels/{incoming,logs,processed,scripts,transcripts}
```

3. Copy the watcher script into place:

```bash
cp scripts/watch_transcribe.sh /home/waigisteve/reels/scripts/watch_transcribe.sh
chmod +x /home/waigisteve/reels/scripts/watch_transcribe.sh
```

4. Create the Whisper virtual environment and install dependencies.
5. Copy the service file into the user systemd directory:

```bash
mkdir -p ~/.config/systemd/user
cp service/reels-transcriber.service ~/.config/systemd/user/reels-transcriber.service
systemctl --user daemon-reload
systemctl --user enable --now reels-transcriber.service
```

6. Confirm that `D:\reels` and `D:\reels\transcripts` exist.

## Cost Profile

### Current Local Cost Model

Primary costs are shifted from subscription fees to local compute and storage:

- One-time setup effort
- CPU time for Whisper inference
- Disk space for source media and transcript outputs
- Electricity consumed during transcription runs

### Savings Relative to Commercial Transcription Tools

The local approach avoids recurring per-minute or per-seat pricing typical of hosted transcription platforms. For a personal knowledge-base workflow with dozens of short clips, that is usually the strongest economic advantage.

The tradeoff is operational ownership:

- You manage installation and break/fix work
- Accuracy tuning is on you
- There is no hosted API, search UI, or team workflow out of the box
- Throughput is bounded by local hardware

### Where Commercial Tools Still Win

- Managed scaling
- Better collaboration features
- Built-in search and analytics
- Better operational visibility
- Less setup and maintenance

## Production Gaps

The current implementation is useful but still fragile in several areas:

- Polling with `find` every 30 seconds instead of event-driven file watching
- Fixed model and no per-job configuration
- No structured metadata store
- No explicit retry queue or dead-letter handling
- No checksum-based deduplication
- No transcript post-processing pipeline
- No API or UI for querying the knowledge base
- No automated tests around the watcher behavior
- Runtime code and runtime data are mixed across Windows and WSL paths

## Recommended Next Steps

1. Separate code, configuration, and generated data
2. Move the live watcher script under repo control and deploy from the repo
3. Replace polling with filesystem events where practical
4. Persist job state in SQLite or Postgres instead of `.done` files
5. Add transcript metadata and source provenance
6. Add a retrieval layer for local search and study workflows
7. Add tests for file filtering, deduplication, and output handling
8. Containerize the runtime if you want portability beyond one workstation

## Notes

- This repo intentionally ignores source recordings, generated transcripts, logs, and virtual environments.
- The large note at `transcripts/transcription local solution.txt` is treated as planning material, not the authoritative implementation spec.
