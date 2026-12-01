"""Consistent interactive charts driven by supplied data."""
import plotly.express as px
import streamlit as st


def plot_counts(values, title=None, kind="bar"):
    frame = values.rename("Count").rename_axis("Category").reset_index()
    if kind == "line":
        figure = px.line(frame, x="Category", y="Count", markers=True)
    else:
        figure = px.bar(frame, x="Category", y="Count", text_auto=True)
    figure.update_traces(marker_color="#9674E4")
    render_chart(figure, title)


def plot_comparison(frame, ylabel="Complaints"):
    index = frame.index.name or "Category"
    data = frame.rename_axis(index).reset_index()
    figure = px.bar(data, x=index, y=list(frame.columns), barmode="group",
                    color_discrete_sequence=["#9674E4", "#428AA7", "#B18B55"])
    render_chart(figure, ylabel=ylabel)


def plot_confusion(frame):
    figure = px.imshow(frame, text_auto=True, aspect="auto", color_continuous_scale="Purples",
                        labels={"x": "Predicted category", "y": "Actual category", "color": "Complaints"})
    render_chart(figure, ylabel="Actual category", height=420)


def render_chart(figure, title=None, ylabel="Complaints", height=300):
    dark = st.session_state.get("appearance") == "Dark"
    figure.update_layout(template="plotly_dark" if dark else "plotly_white", title=title,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI", "color": "#EDF1FA" if dark else "#17233F"},
        margin={"l": 10, "r": 10, "t": 35, "b": 10}, height=height,
        xaxis_title=None, yaxis_title=ylabel)
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})
