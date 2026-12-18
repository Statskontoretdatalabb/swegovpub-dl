# swegovpub-dl

Find Swedish public sector publications and get straight to the PDFs.

Browse [JSON catalogues by agency](https://github.com/Statskontoretdatalabb/swegovpub-catalogue)
or explore the full metadata on
[Hugging Face](https://huggingface.co/datasets/Statskontoretdatalabb/SweGovPub-Catalogue).

**Build a catalogue** with [uv](https://docs.astral.sh/uv/) from this checkout.

```sh
uv run swegovpub-dl --list-sources
uv run swegovpub-dl skogsstyrelsen -o publications.json
```

**Use it in Python**. Add `"swegovpub-dl @ git+https://github.com/Statskontoretdatalabb/swegovpub-dl.git@main"` to `project.dependencies` in `pyproject.toml`.

```python
import asyncio
from swegovpub_dl import discover

for publication in asyncio.run(discover("skogsstyrelsen")):
    for pdf in publication.resources:
        print(publication.title, pdf.url)
```
