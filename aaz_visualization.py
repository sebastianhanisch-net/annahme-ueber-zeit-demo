"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import aaz_constants as C
from aaz_format import niveaus, z


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legende=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.22), showlegend=legende,
                      plot_bgcolor="rgba(0,0,0,0)", separators=",.")
    return lock_axes(fig)


# --- Buchungsfolge -----------------------------------------------------------------------------------------------------------------------------

FOLGE_ZEILEN = ("Anfrage", "Theft-Lesart", "Buchungsgrenzen", "je Periode neu", "DP")


def build_folge(a):
    """Eine Zeile je Regel, eine Spalte je Periode. Farbe = Klasse der Anfrage; ausgefüllt = angenommen, offen = abgelehnt. Spalten, in denen die
    Theft-Lesart und die Buchungsgrenzen verschieden entscheiden, sind hinterlegt."""
    verlaeufe = (None, a.theft, a.grenze, a.neu, a.dp)
    fig = go.Figure()
    for t in a.abweichungen():
        fig.add_vrect(x0=t + 0.5, x1=t + 1.5, fillcolor=C.FARBE_ABWEICHUNG, line_width=0, layer="below")
    for zeile, (name, v) in enumerate(zip(FOLGE_ZEILEN, verlaeufe)):
        for klasse in range(3):
            perioden = [t for t, k in enumerate(a.folge) if k == klasse]
            if not perioden:
                continue
            if v is None:
                symbole = ["circle"] * len(perioden)
                texte = [f"Periode {t + 1}: Anfrage {C.KLASSEN_NAMEN[klasse]}" for t in perioden]
            else:
                symbole = ["circle" if v.angenommen[t] else "circle-open" for t in perioden]
                texte = [f"Periode {t + 1}: {C.KLASSEN_NAMEN[klasse]} {'angenommen' if v.angenommen[t] else 'abgelehnt'} "
                         f"({v.frei_vorher[t]} Plätze frei)" for t in perioden]
            fig.add_trace(go.Scatter(
                x=[t + 1 for t in perioden], y=[name] * len(perioden), mode="markers", name=C.KLASSEN_NAMEN[klasse],
                legendgroup=str(klasse), showlegend=zeile == 0, text=texte, hovertemplate="%{text}<extra></extra>",
                marker=dict(size=9, symbol=symbole, color=C.KLASSEN_FARBEN[klasse], line=dict(width=1.6, color=C.KLASSEN_FARBEN[klasse]))))
    fig.update_yaxes(categoryorder="array", categoryarray=list(FOLGE_ZEILEN)[::-1], type="category")
    fig.update_xaxes(title_text="Periode", range=[0.3, len(a.folge) + 0.7])
    return _base(fig, 320)


# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------

def build_mischung(zeilen, mischung):
    x = [r["mischung"] for r in zeilen]
    fig = go.Figure()
    for schluessel, name, farbe in (("kein", "gar kein Schutz", C.FARBE_KEIN), ("emsr_theft", "Theft-Lesart", C.FARBE_THEFT),
                                    ("emsr_grenze", "Buchungsgrenzen", C.FARBE_GRENZE)):
        fig.add_trace(go.Scatter(x=x, y=[r[schluessel] for r in zeilen], mode="lines+markers", name=name, line=dict(color=farbe, width=2.5),
                                 customdata=[niveaus(r["niveaus"]) for r in zeilen],
                                 hovertemplate="Mischung %{x}: %{y:.2f} % (EMSR-b %{customdata})<extra>" + name + "</extra>"))
    fig.add_vline(x=mischung, line_dash="dot", line_color="rgba(128,128,128,0.9)")
    fig.update_xaxes(title_text="Mischung (0 = Blöcke, 1 = gleichmäßig)")
    fig.update_yaxes(title_text="Verlust gegen die DP (%)", rangemode="tozero")
    return _base(fig)


# --- Experiment 2 ------------------------------------------------------------------------------------------------------------------------------

def build_flaeche(f, hand):
    """Verlust jedes Paars (y1, y2) je Lesart; Marken: Handpaar, bestes Paar der Lesart, EMSR-b-Paar."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Theft-Lesart", "Buchungsgrenzen"), horizontal_spacing=0.08)
    zmax = float(max(np.nanmax(f.theft), np.nanmax(f.grenze)))
    n = f.theft.shape[0]
    achse = list(range(n))
    for spalte, (matrix, bestes) in enumerate(((f.theft, f.paar_theft), (f.grenze, f.paar_grenze)), start=1):
        # Matrix [y1, y2]: y1 auf der x-Achse, y2 auf der y-Achse, deshalb transponiert
        fig.add_trace(go.Heatmap(x=achse, y=achse, z=np.round(matrix.T, 4), zmin=0, zmax=max(zmax, 1e-9), colorscale="YlOrRd", showscale=spalte == 2,
                                 colorbar=dict(title=dict(text="Verlust %", side="top"), nticks=4),
                                 hovertemplate="y1 = %{x}, y2 = %{y}: %{z:.2f} %<extra></extra>"), row=1, col=spalte)
        for name, paar, symbol, farbe in (("bestes Paar", bestes, "star", "#1f4e79"), ("EMSR-b", f.emsr, "x", "#000000"),
                                          ("von Hand", hand, "circle-open", "#2F6B65")):
            fig.add_trace(go.Scatter(x=[paar[0]], y=[paar[1]], mode="markers", name=name, legendgroup=name, showlegend=spalte == 1,
                                     marker=dict(symbol=symbol, size=13, color=farbe, line=dict(width=2, color=farbe)),
                                     hovertemplate=f"{name}: {niveaus(paar)}<extra></extra>"), row=1, col=spalte)
        fig.update_xaxes(title_text="y1", row=1, col=spalte, range=[-0.5, n - 0.5])
        fig.update_yaxes(title_text="y2" if spalte == 1 else None, row=1, col=spalte, range=[-0.5, n - 0.5])
    return _base(fig, 420)


# --- Experiment 3 ------------------------------------------------------------------------------------------------------------------------------

NEU_LABEL = {1: "einmal", 2: "2-mal", 4: "4-mal", 8: "8-mal", 0: "je Periode"}


def build_neu(werte, gewaehlt):
    x = [NEU_LABEL[k] for k in werte]
    fig = go.Figure()
    for i, name, farbe in ((0, "Theft-Lesart", C.FARBE_THEFT), (1, "Buchungsgrenzen", C.FARBE_GRENZE)):
        fig.add_trace(go.Bar(x=x, y=[werte[k][i] for k in werte], name=name, marker_color=farbe,
                             marker_line=dict(color="#000000", width=[2 if k == gewaehlt else 0 for k in werte]),
                             text=[z(werte[k][i], 2) for k in werte], textposition="outside",
                             hovertemplate="%{x}: %{y:.2f} %<extra>" + name + "</extra>"))
    fig.add_hline(y=0, line_color=C.FARBE_DP, line_width=3)
    spitze = max(v for paar in werte.values() for v in paar)
    fig.update_yaxes(title_text="Verlust gegen die DP (%)", range=[0, max(spitze * 1.25, 0.5)])
    fig.update_xaxes(title_text="Zahl der Berechnungen der Niveaus (DP = Nulllinie)", type="category")
    fig.update_layout(barmode="group")
    return _base(fig)


# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------

RASTER_REGELN = (("kein", "kein Schutz", C.FARBE_KEIN), ("emsr_theft", "EMSR-b Theft", C.FARBE_THEFT),
                 ("emsr_grenze", "EMSR-b Grenzen", C.FARBE_GRENZE), ("abg_theft", "bestgewählt Theft", "#d9a441"),
                 ("abg_grenze", "bestgewählt Grenzen", "#7fa66f"), ("neu_periode", "je Periode neu", C.FARBE_NEU))


def build_raster(zeilen):
    fig = go.Figure()
    for schluessel, name, farbe in RASTER_REGELN:
        fig.add_trace(go.Box(y=[round(r[schluessel], 3) for r in zeilen], name=name, marker_color=farbe, boxpoints="outliers"))
    fig.update_yaxes(title_text="Verlust gegen die DP (%)", rangemode="tozero")
    return _base(fig, 400, legende=False)
