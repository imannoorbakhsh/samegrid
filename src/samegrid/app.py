"""A small web page for samegrid. The statistics are in samegrid.table.

Run: uv run --extra app streamlit run src/samegrid/app.py
demo/index.html runs this same file in the browser, with the example switched on.
"""
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from samegrid.table import analyse, read_csv

EXAMPLE = Path(__file__).parents[2] / "examples" / "example.csv"


def draw(result):
    """Return a figure with both group maps and their difference, from analyse()."""
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5), layout="constrained")
    look = {"origin": "lower", "extent": result["bounds"], "aspect": "auto"}
    top = max(result["map_a"].max(), result["map_b"].max())
    for ax, key, name in zip(axes, ("map_a", "map_b"), result["groups"], strict=False):
        im = ax.imshow(result[key], vmin=0, vmax=top, **look)
        ax.set_title(name)
    fig.colorbar(im, ax=axes[1], label="share of points")
    lim = np.abs(result["diff"]).max() or 1
    im = axes[2].imshow(result["diff"], cmap="RdBu_r", vmin=-lim, vmax=lim, **look)
    if result["marked"].any():
        look.pop("aspect")
        axes[2].contour(result["marked"].astype(float), levels=[0.5], colors="black",
                        linewidths=1.3, **look)
    axes[2].set_title(f"{result['groups'][1]} minus {result['groups'][0]}")
    fig.colorbar(im, ax=axes[2], label="difference")
    return fig


def show(data, equal_weight):
    """Put the result for a CSV, given as bytes, on the page."""
    try:
        result = analyse(read_csv(data), equal_weight=equal_weight)
    except ValueError as err:
        st.error(str(err))
        return
    st.subheader(result["sentence"])
    if result["warning"]:
        st.warning(result["warning"])
    left, right, third = st.columns(3)
    left.metric("p", f"{result['p']:.4f}")
    right.metric("Lowest possible p", f"{result['lowest_p']:.4f}")
    third.metric("Samples", f"{result['samples'][0]} and {result['samples'][1]}")
    st.markdown("**Check of the design.** Group A is "
                f"{result['groups'][0]!r}, group B is {result['groups'][1]!r}.")
    st.text(result["design"])
    fig = draw(result)
    st.pyplot(fig)
    plt.close(fig)
    if result["marked"].any():
        st.write("Outlined areas differ more than chance shuffling would explain, checked for the "
                 "whole map at once.")
    else:
        st.write("No area is outlined. This does not mean that the groups are the same.")
    st.caption("p comes from random shuffles, so it can land slightly beside the lowest possible "
               "value. The grid covers the range of all points together.")


st.set_page_config(page_title="samegrid", layout="wide")
st.title("samegrid")
st.write("Are two density maps really different? Upload a CSV with the columns x, y, sample and "
         "group. There must be two groups. A sample is one patient or one day, not one point.")
st.write("If the same patient is in both groups, add a column called stratum with the patient's "
         "name. The file is read in memory and is not saved.")
equal = st.checkbox("Give every sample the same weight", help="Use this if the samples of one "
                    "group have far more points. Decide it before you look at the result.")
upload = st.file_uploader("CSV file", type="csv")
if upload is not None:
    show(upload.getvalue(), equal)
elif st.toggle("Show a made-up example", value=os.environ.get("SAMEGRID_SHOW_EXAMPLE") == "1"):
    show(EXAMPLE.read_bytes(), equal)
