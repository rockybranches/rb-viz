"""Plotly figures (install rb-viz with the `plotly` extra). Functions return `go.Figure`."""
from collections.abc import Sequence

import numpy as np
import polars as pl

from ._frames import floats, keep, labelled
from .palette import Scheme, sampled_colors
from .style import plotly_template


def stacked_share_bars(shares: pl.DataFrame, order: Sequence[str] | None = None, *, label: str | None = None,
                       title: str = "", group_label: str = "Hole #", part_label: str = "Element",
                       value_label: str = "Weight", width: int | None = 400, scheme: Scheme = "light"):
    """One stacked bar per row of `shares`, one segment per value column, each bar summing to 1.

    The Rimrock report's "per-hole Au correlation": rows are holes, columns are elements, values
    are each element's share of the hole. The rows are named by the `label` column, or by the
    first column when it holds text. order: the rows left to right (e.g. north to south).
    Segments carry their part's name, so the chart reads without the legend.
    """
    import plotly.express as px

    groups, rest = labelled(shares, label)
    columns = {c: floats(rest[c]) for c in rest.columns}
    long = pl.DataFrame({group_label: [g for g in groups for _ in columns],
                         part_label: [c for _ in groups for c in columns],
                         value_label: [float(columns[c][i]) for i in range(len(groups)) for c in columns]},
                        schema={group_label: pl.String, part_label: pl.String, value_label: pl.Float64})
    parts = sorted(columns)
    fig = px.bar(long, x=group_label, y=value_label, color=part_label, text=part_label,
                 category_orders={part_label: parts, group_label: list(order if order is not None else groups)},
                 color_discrete_sequence=sampled_colors(len(parts)), width=width, template=plotly_template(scheme))
    fig.update_traces(marker_line_color=fig.layout.template.layout.paper_bgcolor, marker_line_width=1,
                      textposition="inside", insidetextanchor="middle")
    fig.update_yaxes(showgrid=False, showticklabels=False, visible=False)
    fig.update_layout(title=title or None, margin=dict(l=0, r=0, t=36 if title else 8, b=0), barmode="stack",
                      uniformtext_minsize=10, uniformtext_mode="hide", legend=dict(y=0.95),
                      yaxis=dict(range=[0, 1]))
    return fig


def share_pie(shares: pl.DataFrame, *, label: str | None = None, title: str = "",
              colors: Sequence[str] | None = None, part_label: str = "Element", scheme: Scheme = "light"):
    """The parts of one whole (one hole's element weights) as a pie, labelled inside the slices.

    shares: two columns, the part names and one number per part. The names are the `label`
    column, or the first column when it holds text.
    colors: one per part in sorted order; by default sampled from 'Paired', so the same part has
    the same colour in every pie made from the same set of parts.
    """
    import plotly.express as px

    names, rest = labelled(shares, label)
    if rest.width != 1:
        raise ValueError(f"share_pie needs one value column beside the part names; got {rest.columns}")
    data = pl.DataFrame({part_label: names, "Value": floats(rest.to_series())},
                        schema={part_label: pl.String, "Value": pl.Float64})
    parts = sorted(names)
    fig = px.pie(data, names=part_label, values="Value", category_orders={part_label: parts},
                 color=part_label, color_discrete_sequence=list(colors or sampled_colors(len(parts))),
                 template=plotly_template(scheme))
    fig.update_traces(textposition="inside", sort=False)
    fig.update_layout(title_text=title or None)
    return fig


def correlation_heatmap(corr: pl.DataFrame, *, label: str | None = None, title: str = "",
                        scheme: Scheme = "light"):
    """A correlation matrix, −1 to 1, with r in the tooltip. The web component's twin.

    corr: as for `figures.correlation_heatmap`: rows named by the `label` column or the first
    text column, or by the column names when there is neither.
    """
    import plotly.graph_objects as go

    from .figures import _matrix

    row_names, column_names, values = _matrix(corr, label)
    template = plotly_template(scheme)
    fig = go.Figure(go.Heatmap(
        z=values, x=column_names, y=row_names,
        zmin=-1, zmax=1, xgap=1, ygap=1, colorscale=template.layout.colorscale.diverging,
        colorbar=dict(title=dict(text="r"), thickness=12),
        hovertemplate="%{y} – %{x}: r = %{z:.2f}<extra></extra>"))
    fig.update_layout(template=template, title=title or None, margin=dict(l=60, r=10, t=40 if title else 10, b=60),
                      xaxis=dict(showgrid=False, type="category"),
                      yaxis=dict(showgrid=False, type="category", autorange="reversed"))
    return fig


def ranked_bars(values: pl.DataFrame, *, label: str | None = None, xlabel: str = "", title: str = "",
                limit: int | None = 14, scheme: Scheme = "light"):
    """Horizontal bars, largest at the top. The web component's twin.

    values: as for `figures.ranked_bars`: the labels and one number per label.
    """
    import plotly.graph_objects as go

    from .figures import _ranked

    names, numbers = _ranked(values, label, True, limit)
    fig = go.Figure(go.Bar(x=numbers[::-1], y=names[::-1], orientation="h",
                           hovertemplate="%{y}: %{x:.3f}<extra></extra>"))
    fig.update_layout(template=plotly_template(scheme), title=title or None, bargap=0.35,
                      margin=dict(l=80, r=16, t=40 if title else 8, b=40),
                      xaxis=dict(title=dict(text=xlabel)), yaxis=dict(showgrid=False, type="category"))
    return fig


def cross_plot(frame: pl.DataFrame, x: str, y: str, *, highlight: str | None = None, value=None,
               label: str | None = None, log: bool = True, scheme: Scheme = "light"):
    """One measure against another, on log axes by default (points at or below zero are left out).

    highlight / value: a column and one of its values (e.g. "hole", "R9"): those rows are drawn
    in colour on top of the others in grey. label: a column named in the tooltip (sample ids).
    """
    import plotly.graph_objects as go

    template = plotly_template(scheme)
    xs, ys = floats(frame[x]), floats(frame[y])
    usable = ~np.isnan(xs) & ~np.isnan(ys)
    if log:
        with np.errstate(invalid="ignore"):
            usable &= (xs > 0) & (ys > 0)
    df = keep(frame, usable)
    colorway = template.layout.colorway
    grey = template.layout.xaxis.linecolor

    def trace(rows: pl.DataFrame, name: str, color: str, size: int):
        text = [str(v) for v in rows[label].to_list()] if label else None
        return go.Scattergl(x=rows[x].to_numpy(), y=rows[y].to_numpy(), mode="markers", name=name, text=text,
                            hovertemplate=("%{text}<br>" if label else "") + f"{x} %{{x}}<br>{y} %{{y}}<extra></extra>",
                            marker=dict(color=color, size=size, line=dict(color=template.layout.paper_bgcolor, width=1)))

    if highlight is not None:
        mine = np.array([v == value for v in df[highlight].to_list()], dtype=bool)
        traces = [trace(keep(df, ~mine), "Others", grey, 6), trace(keep(df, mine), str(value), colorway[0], 8)]
    else:
        traces = [trace(df, "Samples", colorway[0], 7)]
    fig = go.Figure(traces)
    kind = "log" if log else "linear"
    suffix = " (log)" if log else ""
    fig.update_layout(template=template, showlegend=highlight is not None, margin=dict(l=60, r=10, t=30, b=50),
                      legend=dict(orientation="h", y=1.08, x=0),
                      xaxis=dict(type=kind, title=dict(text=f"{x}{suffix}")),
                      yaxis=dict(type=kind, title=dict(text=f"{y}{suffix}")))
    return fig


def log_histogram(groups: dict[str, pl.Series], *, title: str = "value", bin_size: float | None = None,
                  scheme: Scheme = "light"):
    """Overlaid histograms of log10(value), each as a percentage of its own group.

    groups: name → values (a polars Series or any sequence). Zero, negative and missing values
    are left out. With several groups the first is drawn in grey (the "others") and the rest in
    the series colours.
    """
    import plotly.graph_objects as go

    template = plotly_template(scheme)
    many = len(groups) > 1
    colors = ([template.layout.xaxis.linecolor] if many else []) + list(template.layout.colorway)
    if len(groups) > len(colors):
        raise ValueError(f"log_histogram compares at most {len(colors)} groups; got {len(groups)}")
    bins = dict(xbins=dict(size=bin_size)) if bin_size else dict(nbinsx=40)
    fig = go.Figure()
    for color, (name, values) in zip(colors, groups.items()):
        v = floats(values)
        with np.errstate(invalid="ignore"):
            v = v[v > 0]
        fig.add_trace(go.Histogram(x=np.log10(v), name=str(name), histnorm="percent", opacity=0.75,
                                   marker=dict(color=color), **bins))
    fig.update_layout(template=template, barmode="overlay", bargap=0.04, showlegend=many,
                      legend=dict(orientation="h", y=1.08, x=0), margin=dict(l=50, r=10, t=30 if many else 10, b=50),
                      xaxis=dict(title=dict(text=f"log₁₀ {title}")), yaxis=dict(title=dict(text="% of samples")))
    return fig


def strip_log(intervals: pl.DataFrame, columns: Sequence[str], *, top: str = "from", base: str = "to",
              category: str | None = None, log: bool = False, depth_label: str = "Depth",
              titles: dict[str, str] | None = None, height: int | None = None, scheme: Scheme = "light"):
    """A drill hole as tracks side by side against depth, with zoom and tooltips.

    intervals: one row per sampled interval with its top and base depth. columns: one filled
    step track each. category: a text column (lithology) drawn as coloured bands in a first,
    narrower track; the name is in the tooltip. log: log axes for tracks that are all positive.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    from .figures import _steps
    from .palette import categorical_colors, LITHOLOGY

    template = plotly_template(scheme)
    df = intervals.sort(top, maintain_order=True)
    tops, bases = floats(df[top]), floats(df[base])
    titles = dict(titles or {})
    tracks = ([category] if category else []) + list(columns)
    if not tracks:
        raise ValueError("strip_log needs at least one column or a category")
    widths = ([0.6] if category else []) + [1.0] * len(columns)
    fig = make_subplots(rows=1, cols=len(tracks), shared_yaxes=True, horizontal_spacing=0.012,
                        column_widths=widths, subplot_titles=[titles.get(t, t) for t in tracks])
    color = template.layout.colorway[0]
    for i, track in enumerate(tracks, start=1):
        if track == category:
            names = df[category].to_list()
            named = np.array([v is not None and v != "" for v in names], dtype=bool)
            names = [v for v, ok in zip(names, named) if ok]
            colors = categorical_colors(names, known=LITHOLOGY)
            thickness = bases[named] - tops[named]
            fig.add_trace(go.Bar(orientation="h", x=[1] * len(names), y=(tops[named] + bases[named]) / 2,
                                 width=np.where(thickness == 0, 1, thickness), text=[str(v) for v in names],
                                 textposition="none", marker=dict(color=[colors[v] for v in names], line_width=0),
                                 hovertemplate="%{text}<extra></extra>"), row=1, col=i)
            fig.update_xaxes(showticklabels=False, range=[0, 1], showgrid=False, zeroline=False, fixedrange=True, row=1, col=i)
            continue
        values = floats(df[track])
        x, y = _steps(tops, bases, values)
        # one trace per unbroken run of intervals: a single filled trace would shade across the gaps
        keep = ~np.isnan(x)
        for run in np.split(np.arange(len(x)), np.flatnonzero(~keep)):
            run = run[keep[run]]
            if len(run):
                fig.add_trace(go.Scatter(x=x[run], y=y[run], mode="lines", line=dict(color=color, width=1.5),
                                         fill="tozerox", fillcolor=_rgba(color, 0.2), hoverinfo="skip"), row=1, col=i)
        fig.add_trace(go.Scatter(x=values, y=(tops + bases) / 2, mode="markers", marker=dict(size=8, opacity=0),
                                 hovertemplate=f"{track} %{{x}}<extra></extra>"), row=1, col=i)
        finite = values[np.isfinite(values)]
        fig.update_xaxes(type="log" if log and len(finite) and (finite > 0).all() else "linear", side="top",
                         fixedrange=True, row=1, col=i)
    bottom, first = float(np.nanmax(bases)), min(0.0, float(np.nanmin(tops)))
    pad = max(1.0, (bottom - first) * 0.01)
    fig.update_yaxes(range=[bottom + pad, first - pad], zeroline=False)
    fig.update_yaxes(title_text=depth_label, row=1, col=1)
    fig.update_annotations(font_size=11, yshift=18)  # track titles above the top axes
    fig.update_layout(template=template, showlegend=False, hovermode="y unified", bargap=0,
                      height=height or int(min(1400, max(560, 14 * len(df) + 120))), margin=dict(l=58, r=8, t=64, b=20))
    return fig


def holes_3d(collars: pl.DataFrame, intervals: pl.DataFrame, value: str, *, hole: str = "hole",
             top: str = "from", base: str = "to", depth_scale: float = 1.0, value_title: str | None = None,
             axis_titles: Sequence[str] = ("Easting", "Northing", "Elevation"), scheme: Scheme = "light"):
    """Drill holes in 3D: a line per hole from its collar, a marker per assayed interval.

    collars: one row per hole, with the hole id (the `hole` column, as in `intervals`) and columns
      x, y, z (collar position), azimuth (degrees clockwise from north), inclination (degrees
      below horizontal; 90 = vertical) and length.
    intervals: rows with the hole id, top and base depth along the hole, and the value column.
      Markers are coloured and sized by log10(value); values at or below zero are left out.
    depth_scale: multiplies depths into the units of x, y, z (0.3048 for feet on a metre grid).
    """
    import plotly.graph_objects as go

    template = plotly_template(scheme)
    t = template.layout

    def number(row, name, default):
        v = row.get(name, default)
        return np.nan if v is None else v

    def offset(row, distance):
        inc, az = np.radians(number(row, "inclination", 90.0)), np.radians(number(row, "azimuth", 0.0))
        horizontal = distance * np.cos(inc)
        return horizontal * np.sin(az), horizontal * np.cos(az), -distance * np.sin(inc)

    with np.errstate(invalid="ignore"):
        data = keep(intervals, floats(intervals[value]) > 0)
    logs = np.log10(floats(data[value]))
    cmin, cmax = (float(logs.min()), float(logs.max())) if len(logs) else (0.0, 1.0)
    ticks = list(range(int(np.ceil(cmin)), int(np.floor(cmax)) + 1))
    fig = go.Figure()
    bar_drawn = False
    for c in collars.iter_rows(named=True):
        hole_id = c[hole]
        # a missing number is null in polars; as NaN it leaves a gap, as it did with pandas
        c = {**c, **{k: np.nan if c[k] is None else c[k] for k in ("x", "y", "z", "length")}}
        dx, dy, dz = offset(c, c["length"] * depth_scale)
        fig.add_trace(go.Scatter3d(x=[c["x"], c["x"] + dx], y=[c["y"], c["y"] + dy], z=[c["z"], c["z"] + dz],
                                   mode="lines+text", text=[str(hole_id), ""], textposition="top center",
                                   line=dict(color=t.xaxis.tickfont.color, width=3), hoverinfo="skip", showlegend=False))
        rows = keep(data, [v == hole_id for v in data[hole].to_list()])
        if rows.is_empty():
            continue
        mid = (floats(rows[top]) + floats(rows[base])) / 2 * depth_scale
        px, py, pz = offset(c, mid)
        lv = np.log10(floats(rows[value]))
        size = 2 + 6.6 * np.clip((lv - cmin) / ((cmax - cmin) or 1), 0, 1)
        colorbar = None
        if not bar_drawn:
            colorbar = dict(title=dict(text=value_title or value), len=0.6, thickness=12)
            if ticks:
                colorbar.update(tickvals=ticks, ticktext=[f"{10.0 ** k:g}" for k in ticks])
            bar_drawn = True
        fig.add_trace(go.Scatter3d(
            x=c["x"] + px, y=c["y"] + py, z=c["z"] + pz, mode="markers", name=str(hole_id), showlegend=False,
            customdata=np.column_stack([rows[top].to_numpy(), rows[base].to_numpy(), rows[value].to_numpy()]),
            hovertemplate=f"{hole_id} %{{customdata[0]}}–%{{customdata[1]}}<br>{value_title or value} %{{customdata[2]}}<extra></extra>",
            marker=dict(size=size, color=lv, colorscale=t.colorscale.sequential, cmin=cmin, cmax=cmax,
                        line_width=0, opacity=0.9, colorbar=colorbar)))
    axis = lambda title: dict(title=dict(text=title), gridcolor=t.xaxis.gridcolor, showbackground=False)  # noqa: E731
    fig.update_layout(template=template, margin=dict(l=0, r=0, t=0, b=0),
                      scene=dict(xaxis=axis(axis_titles[0]), yaxis=axis(axis_titles[1]), zaxis=axis(axis_titles[2]),
                                 aspectmode="data", camera=dict(eye=dict(x=1.9, y=-1.3, z=0.9))))
    return fig


def _rgba(color: str, alpha: float) -> str:
    """A hex colour with an alpha channel, as CSS rgba()."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"
