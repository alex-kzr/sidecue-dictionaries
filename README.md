# SideCue Dictionaries

[SideCue](https://github.com/alex-kzr/sidecue) uses these terminology packs to help recognize technical vocabulary. The corpus contains English technical terms, Russian descriptions, and aliases that reflect how people say those terms. The data retains its original languages.

## Contents

| Path | Purpose |
| --- | --- |
| `common.*.json` | 25 current dictionaries covering programming languages, infrastructure, databases, AI and other technical subjects |
| [bundled-provenance.json](bundled-provenance.json) | Source records, revisions, term mappings and licensing notes for bundle v7 |
| [baselines](baselines) | Historical snapshots from v1 through v6 for migration tests |
| [training-scenes-v1.json](training-scenes-v1.json) | Text scenarios for practice prompts |
| [scripts](scripts) | Maintenance scripts for specific version transitions |

## Working with the corpus

Keep dictionary and term identifiers stable. Review aliases shared by multiple packs and update the matching provenance records. Preserve previous snapshots so upgrades can distinguish bundled changes from user edits.

Clone this repository as `dictionaries` beside [core](https://github.com/alex-kzr/sidecue-core) and [desktop](https://github.com/alex-kzr/sidecue-desktop). From their parent directory, run the following checks.

```sh
cargo test --locked --manifest-path core/Cargo.toml --test dictionaries
cd desktop
npm ci
npm test
```

The Rust library embeds the JSON files during compilation. Rebuild the client after changing the corpus.

## Source terms

The supplied terminology package did not include a license. This repository does not assign a new license to that material. Review the [provenance manifest](bundled-provenance.json) before reusing or redistributing the data.
