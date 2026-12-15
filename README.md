# The Perfect Iced Latte

A world map of cafes worth crossing town for: double-shot iced lattes, serious matcha, cinnamon rolls and beautiful rooms. Plain HTML and JSON, served by GitHub Pages.

On an iPhone, open the site in Safari, tap Share, then **Add to Home Screen**. It opens full screen like an app.

## Updating the data

`data/` is generated. Don't edit it by hand. Rebuild it from the private source files with:

```
python3 -I tools/build_public.py <source_dir> . --extra-terms "<private names, comma separated>"
```

The script rewords personal descriptions using `tools/public_text.json`, keeps only cafe facts from the reels file, and refuses to write anything if personal wording is left. When it stops, add public wording for the listed ids to `tools/public_text.json` and run it again.
