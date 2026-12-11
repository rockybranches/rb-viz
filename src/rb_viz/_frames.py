"""How the figure functions read polars tables."""
import numpy as np
import polars as pl


def floats(values) -> np.ndarray:
    """A float array of a column (or any sequence); missing values become NaN."""
    series = values if isinstance(values, pl.Series) else pl.Series(values, strict=False)
    return series.cast(pl.Float64, strict=False).to_numpy().astype(float)


def labelled(frame: pl.DataFrame, label: str | None = None) -> tuple[list[str], pl.DataFrame]:
    """Split a table into its row labels and its value columns.

    The labels are the `label` column, or the first column when that holds text. A table of
    numbers only has no label column: its rows are labelled 0, 1, 2, ...
    """
    if label is None and frame.width and frame.dtypes[0] in (pl.String, pl.Categorical, pl.Enum):
        label = frame.columns[0]
    if label is None:
        return [str(i) for i in range(frame.height)], frame
    return [str(v) for v in frame[label].to_list()], frame.drop(label)


def keep(frame: pl.DataFrame, mask) -> pl.DataFrame:
    """The rows of `frame` where the boolean array `mask` is true."""
    return frame.filter(pl.Series(np.asarray(mask, dtype=bool)))
