# Changelog

## 0.3.1

### Changed
- Python: the figure functions take polars tables instead of pandas ones, and `polars` replaces
  `pandas` in the dependencies. Row names that used to be the pandas index are now a column: the
  one passed as `label=`, or the first column when it holds text. This affects
  `figures.ranked_bars`, `line_series` and `correlation_heatmap`, and `interactive.ranked_bars`,
  `correlation_heatmap`, `stacked_share_bars` and `share_pie` (now a two-column table of part and
  value). `line_series` reads its x values from the names of the value columns.
  `interactive.holes_3d` reads each collar's hole id from the `hole` column. The figures drawn
  from the same numbers are unchanged.
- Python: the `plotly` extra needs plotly 6 or newer, which reads polars tables directly.
- `rb_viz.maps` is unchanged: it takes GeoPandas objects, which are built on pandas.

### Fixed
- `stripLog` no longer fails with a RangeError on a hole with around 100,000 or more intervals
  across its tracks.
- `dataTable`: sorting from the keyboard keeps focus on the heading, so it can be pressed again to
  reverse the sort.
- In Jupyter only the first matplotlib figure of a notebook was shown: the figure functions turned
  interactive mode off again after drawing. They now use `style.rc_context()`, which leaves it alone.

## 0.3.0

rb-viz can be loaded from a CDN: jsDelivr serves each release from this repository's tag at
`https://cdn.jsdelivr.net/gh/rockybranches/rb-viz@<version>/dist/`.

### Added
- Minified builds with source maps: `dist/rb-viz.min.js`, `dist/rb-viz.esm.min.js` and
  `dist/rb-viz.min.css`.
- `dist/cdn.json`: the CDN address of the version and an integrity (SRI) hash for every file.
- A Release workflow: a merge to master with a new version is tagged, published as a GitHub
  release with the HTML tags to copy, and checked against the CDN.
- `scripts/cdn.mjs` (`npm run cdn:snippet`, `npm run cdn:verify`).
- Python: `rb_viz.web.cdn_url()`, `cdn_integrity()`, `cdn_tags()`, and
  `standalone_page(..., assets="cdn")` for a page that loads rb-viz from the CDN.

### Changed
- The built files carry the version in their first line.
- The build fails when `package.json`, `pyproject.toml` and `rb_viz.__version__` disagree.

## 0.2.0

rb-viz becomes the shared visualization library of the rockybranches projects. Before this it
held one notebook.

### Added
- **JavaScript components** (`js/`, built into `dist/`): strip log, correlation and matrix
  heatmaps, ranked bars, cross-plot, plan view, log histogram, 3D drill holes, line overlay;
  Leaflet basemaps, graded points, collar traces, banded area, legend, pin, button, image
  overlay and map-to-PNG; lightbox and gallery, stat tiles, composition bar, sortable table,
  hash router and navigation; light and dark themes.
- **Stylesheet** (`dist/rb-viz.css`): colour tokens, page blocks and map styles.
- **Python package** `rb_viz`: `palette`, `style`, `figures` (matplotlib), `interactive`
  (Plotly), `maps` (folium) and `web` (the built assets, and `standalone_page()` for one-file
  dashboards written from Python).
- One colour definition, `src/rb_viz/tokens.json`, from which the CSS and JavaScript are generated.
- A gallery of every JavaScript component (`npm run gallery`), tests for both halves, and CI.

### Changed
- `notebooks/rimrock.ipynb` draws with `rb_viz` instead of inline matplotlib and
  `rb_rimrock.plots`; a test runs its cells on made-up data.
- The project is a hatchling package; rb-rimrock is in the `notebooks` dependency group
  (`uv sync --group notebooks`).

- Grid lines, secondary text and muted marks in the light theme use the Rocky Branches neutral
  colours from rb-brand (`grid`, `ink-2`, `muted` in `tokens.json`), for every component.

### Fixed (relative to the copies in the other projects)
- Strip logs no longer shade across depths that were not sampled.
- The reachable-area layer sits below markers, so a pin on it keeps its colour, on screen and
  in the exported PNG.
- Marker names are escaped: collar and pin labels on Leaflet maps, and marker tooltips on the
  folium map (Leaflet and folium both treat tooltip text as HTML).

### Removed
- The unused Poetry metadata with its `open3d` dependency, and `requirements.txt`.
