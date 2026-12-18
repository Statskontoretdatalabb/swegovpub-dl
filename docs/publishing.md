# Publishing catalogues

Preview locally under `catalogue/`.

```sh
uv run --locked --group publishing python -m scripts.publish_catalogue
```

**Publish catalogues** runs daily at 04:37 UTC or manually on the default branch.
Set the Actions secret `HF_TOKEN` with write access to
[SweGovPub-Catalogue](https://huggingface.co/datasets/Statskontoretdatalabb/SweGovPub-Catalogue).
Forks must set `HF_DATASET_REPO_ID` to their own dataset.

The workflow publishes changed Parquet files to Hugging Face, then commits minimal
JSON to the Git `data` branch. Failed collections retain their last successful
records. Without a baseline, the workflow skips that agency and reports failure.

For collections unreachable from hosted runners, list space-separated
`source/collection` keys in `RETAIN_ON_TIMEOUT`. A complete timeout with a baseline
then triggers a warning. Live checks still fail.

Check the Actions summary for affected collections. Rerun after a failed push
to bring Git back in sync.
