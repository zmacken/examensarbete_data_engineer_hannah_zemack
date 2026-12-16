# ============================================================
# charts.py
# Graferna som alla sidor använder. Stapeldiagrammet följer
# de här reglerna:
#   - stående staplar
#   - högst 10 staplar
#   - sorterade, med värdet utskrivet vid varje stapel
#   - den stapel som berättelsen handlar om är rosa, resten blå
# ============================================================

import altair as alt
import pandas as pd
import streamlit as st

HIGHLIGHT = "#c95d63"   # lobster pink: det vi vill att läsaren ska se
BASE = "#717ec3"        # glaucous: resten
TEXT = "#1b264f"        # space indigo
MAX_BARS = 10


def bar_chart(df: pd.DataFrame, label: str, value: str, value_title: str,
              highlight: int = 1, unit: str = "", ascending: bool = False):
    """Ritar ett stående stapeldiagram.

    df          = tabellen
    label       = kolumnen med namnen (t.ex. flygbolag)
    value       = kolumnen med siffran
    value_title = text vid y-axeln, t.ex. "Andel avgångar i tid (%)"
    highlight   = hur många av de översta staplarna som ska vara rosa (0 = ingen)
    unit        = text efter siffran vid stapeln, t.ex. " %" eller " min"
    ascending   = True om minst värde ska stå längst till vänster
    """
    if df.empty:
        st.info("Det finns för lite data för det här urvalet.")
        return

    # Sortera och klipp vid 10 staplar
    data = df.sort_values(value, ascending=ascending).head(MAX_BARS).copy()

    # Färg per stapel + texten som skrivs ut vid stapeln
    data["farg"] = [HIGHLIGHT if i < highlight else BASE for i in range(len(data))]
    data["etikett"] = data[value].round(0).astype(int).astype(str) + unit

    # Stående staplar: namnen på x-axeln, värdet på y-axeln.
    # Namnen lutas så att långa flygbolagsnamn får plats.
    x = alt.X(f"{label}:N", sort=None, title=None,          # sort=None = behåll vår ordning
              axis=alt.Axis(labelAngle=-35, labelAlign="right", labelLimit=160, labelFontSize=12,
                            labelOverlap=False))  # visa ALLA namn, även om de står tätt
    y = alt.Y(f"{value}:Q", title=value_title, axis=alt.Axis(grid=False))

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=3).encode(
        x=x, y=y,
        color=alt.Color("farg:N", scale=None, legend=None),  # scale=None = använd färgkoden som den är
        tooltip=[alt.Tooltip(f"{label}:N", title=" "), alt.Tooltip("etikett:N", title=value_title)],
    )
    # Värdet skrivs ovanför varje stapel
    labels = alt.Chart(data).mark_text(baseline="bottom", dy=-4, color=TEXT, fontSize=12).encode(
        x=x, y=y, text="etikett:N",
    )

    st.altair_chart((bars + labels).properties(height=400), width="stretch")


# ============================================================
# Fler graftyper (används på startsidan)
# ============================================================

INDIGO = "#1b264f"
SLATE = "#305252"
LINEN = "#ffeddf"

# Svenska månader för datumaxlar (annars skriver grafen "Dec")
_MONTHS_JS = "['jan','feb','mars','april','maj','juni','juli','aug','sep','okt','nov','dec']"


def donut_chart(df: pd.DataFrame, label: str, value: str, order: list, colors: list,
                center_text: str):
    """Munkdiagram: delar av en helhet, med en stor siffra i mitten.

    order  = i vilken ordning delarna ska ritas (och stå i förklaringen)
    colors = en färg per del, i samma ordning som order
    """
    data = df.copy()
    data["sortering"] = data[label].map({name: i for i, name in enumerate(order)})
    data["andel"] = data[value] / data[value].sum() * 100

    donut = alt.Chart(data).mark_arc(innerRadius=85, stroke=LINEN, strokeWidth=3).encode(
        theta=f"{value}:Q",
        color=alt.Color(f"{label}:N", scale=alt.Scale(domain=order, range=colors), sort=order,
                        legend=alt.Legend(title=None, orient="right", labelFontSize=13)),
        order=alt.Order("sortering:Q"),          # rita delarna i rätt ordning
        tooltip=[alt.Tooltip(f"{label}:N", title=" "),
                 alt.Tooltip("andel:Q", format=".0f", title="Andel (%)")],
    )
    center = alt.Chart(pd.DataFrame({"t": [center_text]})).mark_text(
        fontSize=34, fontWeight="bold", color=INDIGO).encode(text="t:N")

    st.altair_chart((donut + center).properties(height=320), width="stretch")


def line_chart_with_peak(df: pd.DataFrame, date_col: str, value: str, value_title: str,
                         peak_label: str):
    """Linjegraf över tid. Högsta punkten markeras i rosa, och en streckad
    linje visar snittet, så att man direkt ser vad som stack ut."""
    peak = df.loc[[df[value].idxmax()]].assign(etikett=peak_label)
    mean = pd.DataFrame({"snitt": [df[value].mean()]})

    x = alt.X(f"{date_col}:T", title=None,
              axis=alt.Axis(grid=False, labelExpr=f"date(datum.value) + ' ' + {_MONTHS_JS}[month(datum.value)]"))
    y = alt.Y(f"{value}:Q", title=value_title, axis=alt.Axis(grid=False))

    line = alt.Chart(df).mark_line(color=BASE, strokeWidth=2.5, interpolate="monotone").encode(
        x=x, y=y, tooltip=[alt.Tooltip(f"{date_col}:T", title="Dag", format="%Y-%m-%d"),
                           alt.Tooltip(f"{value}:Q", format=".0f", title=value_title)])
    mean_rule = alt.Chart(mean).mark_rule(color=SLATE, strokeDash=[5, 4]).encode(y="snitt:Q")
    dot = alt.Chart(peak).mark_point(color=HIGHLIGHT, filled=True, size=140).encode(x=x, y=y)
    text = alt.Chart(peak).mark_text(color=HIGHLIGHT, dy=-14, fontWeight="bold", fontSize=13
                                     ).encode(x=x, y=y, text="etikett:N")

    st.altair_chart((line + mean_rule + dot + text).properties(height=320), width="stretch")


def heatmap(df: pd.DataFrame, x_col: str, y_col: str, value: str, x_title: str,
            y_order: list, unit: str = ""):
    """Värmekarta: ljus = bra, rosa = sämre, mörkblå = sämst.
    Värdet står skrivet i varje ruta."""
    data = df.copy()
    data["etikett"] = data[value].round(0).astype(int).astype(str) + unit

    # Ljus text på mörka rutor och mörk text på ljusa, så att siffran alltid syns
    lo, hi = data[value].min(), data[value].max()
    dark_from = lo + 0.45 * (hi - lo)

    base = alt.Chart(data).encode(
        x=alt.X(f"{x_col}:O", title=x_title, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{y_col}:O", sort=y_order, title=None),
    )
    rects = base.mark_rect(cornerRadius=3, stroke=LINEN, strokeWidth=2).encode(
        color=alt.Color(f"{value}:Q", scale=alt.Scale(range=[LINEN, HIGHLIGHT, INDIGO]), legend=None),
        tooltip=[f"{y_col}:O", f"{x_col}:O", alt.Tooltip("etikett:N", title=" ")],
    )
    labels = base.mark_text(fontSize=12).encode(
        text="etikett:N",
        color=alt.condition(f"datum.{value} > {dark_from}", alt.value(LINEN), alt.value(INDIGO)),
    )

    st.altair_chart((rects + labels).properties(height=330), width="stretch")
