# Publishing catalogues

Preview both outputs locally with `uv run --locked --group publishing python -m scripts.publish_catalogue`.
This crawls each collection once and writes under ignored `catalogue/`.

| Output | Contents |
| --- | --- |
| `publications/<source>.json` | UTF-8 JSON on the Git `data` branch, sorted by ID, with empty fields omitted |
| `data/<source>.parquet` | Full metadata on Hugging Face, including nested resources and a JSON string for source-specific fields, compressed with Zstandard level 19 |

Both describe currently advertised PDF links. A removed link disappears on a successful refresh.
The CLI emits full JSONL to stdout or a `.jsonl` file. Use `--minimal -o sample.json`
to reproduce the Git projection for one source.

## Enable the daily run

`Statskontoretdatalabb/swegovpub-dl` defaults to
[SweGovPub-Catalogue](https://huggingface.co/datasets/Statskontoretdatalabb/SweGovPub-Catalogue).
For forks or another destination, set the GitHub Actions variable
`HF_DATASET_REPO_ID` to `owner/dataset`. Set the secret `HF_TOKEN` to a token with
write access to the dataset. Allow the workflow to push to `data`. Run **Publish catalogues**
on the default branch once to initialise it. Scheduled runs start at 04:37 UTC.

## Recovery

The previous Parquet revision is the baseline. A failed collection retains its prior
records. Without a baseline, the affected agency is skipped. Healthy updates proceed
and the job reports failure. Check the collection counts in the Actions summary.

Changed Parquet files commit together against the revision read. Git follows only
after a successful Hub sync. Rerun after a failed Git push to reconcile both outputs.
A metadata-only edit can leave Git unchanged. No timestamps are added to records.
