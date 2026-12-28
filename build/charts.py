"""Draw the data charts used in questions and slides from charts.yaml files.

Each entry: file, title, kind (bar, line or group), x (labels), series ({name: values}), y (axis label), source, and
optional label (points to mark on a line), pct (add a percent sign) or fmt (a Python number format). Usage: python3 build/charts.py [folder ...]
"""
import pathlib, sys, yaml
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
ROOT = pathlib.Path(__file__).resolve().parent.parent
INK, GRID, COLORS = "#102844", "#D5DCE4", ["#00897B", "#C27A00"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})


def draw(c, out):
    f, a = plt.subplots(figsize=(9, 5.2), dpi=130)
    names, xs = list(c["series"]), [str(x) for x in c["x"]]
    lab = lambda v: format(v, c.get("fmt", ",")) + ("%" if c.get("pct") else "")
    top = max(v for s in c["series"].values() for v in s)
    for i, n in enumerate(names):
        v = c["series"][n]
        if c["kind"] == "line":
            a.plot(xs, v, color=COLORS[i], lw=2.5, marker="o" if i == 0 else "s", ms=8, label=n)
            show = c["label"] if "label" in c else range(len(v)) if len(v) <= 8 and len(names) == 1 else (0, len(v) - 1)
            for k in show:  # low points get their label underneath, so the line never crosses it
                low = all(v[j] > v[k] for j in (k - 1, k + 1) if 0 <= j < len(v))
                a.annotate(lab(v[k]), (k, v[k]), textcoords="offset points", xytext=(0, -20 if low else 11), ha="center", fontsize=12)
        else:
            w = .62 if len(names) == 1 else .38
            pos = [k + (0 if len(names) == 1 else (i - .5) * .41) for k in range(len(xs))]
            a.bar(pos, v, width=w, color=COLORS[i], label=n)
            for p, y in zip(pos, v): a.annotate(lab(y), (p, y), textcoords="offset points", xytext=(0, 5), ha="center", fontsize=12)
    a.set_xticks(range(len(xs)), xs); a.set_ylim(0, top * 1.16)
    a.set_ylabel(c["y"]); a.set_title(c["title"], loc="left", fontsize=15, fontweight="bold", pad=34 if len(names) > 1 else 14)
    a.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=7, steps=[1, 2, 5, 10], integer=True))
    a.yaxis.set_major_formatter(lambda v, _: format(int(v), ","))
    a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True)
    for s in ("top", "right", "left"): a.spines[s].set_visible(False)
    a.tick_params(length=0)
    if len(names) > 1: a.legend(loc="lower left", bbox_to_anchor=(0, 1), ncol=2, frameon=False, borderaxespad=0.2)
    f.text(.01, .01, "Source: " + c["source"], fontsize=10.5)
    f.tight_layout(rect=(0, .035, 1, 1)); f.savefig(out); plt.close(f)


if __name__ == "__main__":
    dirs = [pathlib.Path(x) for x in sys.argv[1:]] or [ROOT / "review", ROOT / "private/tests", *sorted((ROOT / "units").iterdir())]
    for d in dirs:
        y = d / "charts.yaml"
        if y.exists():
            for c in yaml.safe_load(y.read_text()):
                o = d / c.get("dir", "quiz-images"); o.mkdir(exist_ok=True); draw(c, o / c["file"]); print(d.name, c["file"])
