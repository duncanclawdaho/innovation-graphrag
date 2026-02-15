# Tasks and Subtasks

## Epic A — Platform bootstrap
- [x] A1 Initialize repo
- [x] A2 Install Codex CLI
- [x] A3 Create Codex skill scaffold
- [ ] A4 Configure CI (lint/test)

## Epic B — Data model
- [ ] B1 Canonical document model
  - [ ] B1.1 Paper fields
  - [ ] B1.2 Patent fields
  - [ ] B1.3 Provenance fields
- [ ] B2 Graph schema
  - [ ] B2.1 Node labels
  - [ ] B2.2 Edge types
  - [ ] B2.3 Constraints/indexes
- [ ] B3 Vector payload schema

## Epic C — Ingestion
- [ ] C1 OpenAlex connector
  - [ ] C1.1 Incremental fetch
  - [ ] C1.2 Dedup by DOI/OpenAlex ID
- [ ] C2 Crossref connector
- [ ] C3 Patent connector stub

## Epic D — Extraction
- [ ] D1 Parser integration
- [ ] D2 Entity extraction
- [ ] D3 Relation extraction
- [ ] D4 Claim extraction
- [ ] D5 Confidence + review queue

## Epic E — Retrieval and analysis
- [ ] E1 Hybrid retrieval API
- [ ] E2 Graph traversal expansions
- [ ] E3 Whitespace scoring service
- [ ] E4 Ranked opportunity report endpoint

## Epic F — Voice mode
- [ ] F1 Verify audio transcription path in OpenClaw
- [ ] F2 Enable auto TTS mode for Telegram replies
- [ ] F3 Document exact user workflow for voice conversation
