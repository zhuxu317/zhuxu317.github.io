# Xu Zhu · 朱旭

[Academic homepage](https://zhuxu317.github.io/) · [Heat release rate surrogates](https://zhuxu317.github.io/papers/heat-release-rate-surrogates.html) · [Publication data](https://zhuxu317.github.io/publications.jsonld) · [BibTeX](https://zhuxu317.github.io/bib/xu-zhu.bib)

This site presents algorithms for chemical state reconstruction, heat release rate estimation and turbine flow reconstruction, along with AI tools for computational fluid dynamics. Each publication has a stable page with a research summary, author list, source links, citation metadata and BibTeX.

## Updating the site

GitHub Pages publishes a checked static build on every push to `main`. Only the generated `_site` directory is deployed. The repository and its history are public.

- Edit [profile.json](profile.json) for the biography, affiliation, academic links, tools, page title and research topics. One phrase in square brackets in the biography links to the featured paper. Replace [assets/xu-zhu.jpg](assets/xu-zhu.jpg) with a square JPEG to change the portrait.
- To add a paper, copy a similar record from [publications](publications/) into a new JSON file in that folder. Use a short lowercase filename with hyphens. The filename determines the paper URL. Keep it when updating a preprint to its journal version.
- Set `authors` in publication order, `doi` to the bare DOI and `key` to a unique BibTeX key. Use a numeric issue year. Dates may be YYYY-MM or YYYY-MM-DD. Topics are `reconstruction`, `flows`, `ai` and `turbine`. The `question`, `summary` and `finding` fields form the overview. Related works are identified by their filenames without the extension. Omit optional fields that do not apply.
- To show a figure, add an authorized PNG at `assets/figures/<filename>.png` and include the corresponding `figure` block with its source, figure number, caption and credit. Omit that block for a text-only entry.
- Edit the [longer research note](content/heat-release-rate-surrogates.html) for the featured paper. An internal link starting with `@` resolves to the corresponding publication.
- Check [Actions](https://github.com/zhuxu317/zhuxu317.github.io/actions/workflows/pages.yml) after saving. A failed build leaves the last successful deployment online.

## Local preview

Run `python3 build.py --preview` with Python 3.9 or later. Open `_site/index.html` to browse the full site or `preview.html` for a portable copy. These generated files are replaced on the next build. No third-party Python packages are needed.

## Attribution

Each reproduced figure links to its source edition on the corresponding paper page. Rights to figures remain with their respective holders. ASME originally published the [2022 conference paper](https://doi.org/10.1115/GT2022-83509) and the [2023 journal article](https://zhuxu317.github.io/papers/hpt-inlet-temperature.html). Their figures are copyright © 2022 and 2023 by ASME, respectively. Lato is bundled under the [SIL Open Font License](assets/lato/OFL.txt).
