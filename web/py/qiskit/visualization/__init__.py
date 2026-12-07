"""Charts: in the code editor they appear under your code's output (outside the browser they do nothing)."""


def _show(kind, payload):
    try:
        import ancillia_display  # provided by the code editor's Python worker
    except ImportError:
        return None
    ancillia_display.show(kind, payload)
    return None


def plot_histogram(data, *, legend=None, title=None, **_):
    """A bar chart of counts (or a list of counts) with outcomes in bit order."""
    series = data if isinstance(data, list) else [data]
    _show("histogram", {"series": [{str(k): float(v) for k, v in d.items()} for d in series],
                        "legend": list(legend) if legend else None, "title": title})


def plot_distribution(data, **kw):
    plot_histogram(data, **kw)


__all__ = ["plot_distribution", "plot_histogram"]
