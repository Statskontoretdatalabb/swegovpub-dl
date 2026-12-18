# swegovpub-dl

Find Swedish public sector publications and get straight to the PDFs.

Each record links to the source page and its PDFs. Published catalogues live
on the `data` branch as JSON, with richer metadata on
[Hugging Face](https://huggingface.co/datasets/Statskontoretdatalabb/SweGovPub-Catalogue).

**Build a fresh catalogue** with [uv](https://docs.astral.sh/uv/) from this checkout.

```sh
uv run swegovpub-dl --list-sources
uv run swegovpub-dl skogsstyrelsen -o publications.json
```

**Use it in Python** to explore [Skogsstyrelsen](src/swegovpub_dl/sources/skogsstyrelsen/).

```python
import asyncio
from swegovpub_dl import discover

for publication in asyncio.run(discover("skogsstyrelsen")):
    for pdf in publication.resources:
        print(publication.title, pdf.url)
```
