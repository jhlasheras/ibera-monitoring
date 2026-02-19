import dash
from dash import dcc, html, Input, Output
import plotly.tools as tls
import pandas as pd
import matplotlib.pyplot as plt

import sys
#0sys.path.append('/home/esp9013/GIT/dev_krig/')
#sys.path.append('/home/esp9013/GIT/dev_ccma/')
sys.path.append('/home/spred/pno/python_tools/dev_ccma/')
import os

from src.processing.manage_sqlite import add_running_stats

# --- tus funciones auxiliares ---
# from tu_modulo import plot_obname_rows, add_running_stats

def plot_obname_rows(df, obname, window="24H", weighted_bias=True, nobs_mode="mean",
                     fill_obs=False, min_periods=1, legend_loc="upper left"):
    """
    Una figura por 'obname' con subplots en UNA sola columna (una fila por varname con observaciones).
    Eje izq: fg_bias_win; eje der: nobs_win (línea dashed o área) + LEYENDA.
    """
    d0 = df[df["obname"] == obname].copy()
    if d0.empty:
        print(f"No hay datos para obname={obname}")
        return None

    # calcula rolling si falta
    if not {"fg_bias_win", "nobs_win"}.issubset(d0.columns):
        d0 = add_running_stats(d0, window=window, weighted_bias=weighted_bias,
                               nobs_mode=nobs_mode, min_periods=min_periods)

    # sólo varnames con alguna observación total
    var_ok = (d0.groupby("varname")["nobs_total_sum"].sum() > 0)
    varlist = sorted(var_ok[var_ok].index.tolist())

    # limitar a las variables deseadas
    var_filter = ['synop', 'temp', 'aircraft']
    varlist = [v for v in varlist if v in var_filter]

    if not varlist:
        print(f"{obname}: sin varnames de interés (filtro={var_filter}).")
        return None

    nrows = len(varlist)
    fig, axes = plt.subplots(nrows, 1, figsize=(11, 2.8 * nrows), sharex=True)
    if nrows == 1:
        axes = [axes]

    for ax, var in zip(axes, varlist):
        sub = d0[d0["varname"] == var].sort_values("dtg")
        ax2 = ax.twinx()

        # bias (izquierda)
        ln_bias, = ax.plot(sub["dtg"], sub["fg_bias_win"], label="bias",
                           linewidth=0.8, c='darkred', alpha=0.8)
        ax.axhline(y=0, color='k', linestyle='--', linewidth=0.8)

        # nobs (derecha)
        if fill_obs:
            fill = ax2.fill_between(sub["dtg"], 0, sub["nobs_win"], alpha=0.4, label="nobs")
            handles = [ln_bias, fill]
            labels = ["bias", "nobs"]
        else:
            ln_nobs, = ax2.plot(sub["dtg"], sub["nobs_win"], linestyle="--", label="nobs")
            handles = [ln_bias, ln_nobs]
            labels = ["bias", "nobs"]

        ax.set_title(f"{obname} · {var}")
        ax.set_ylabel("fg_bias")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax2.set_ylabel("nobs")

        ax.legend(handles, labels, loc=legend_loc, ncol=2, frameon=True, fontsize=9)

    axes[-1].set_xlabel("Fecha (DTG)")
    fig.suptitle(f"{obname} · window={window} · nobs={nobs_mode} · weighted_bias={weighted_bias}", y=0.99)
    fig.tight_layout()
    return fig




# Ejemplo de función que llama a tu plot y lo convierte a Plotly
def plot_to_plotly(fig):
    """Convierte una figura matplotlib a plotly."""
    return tls.mpl_to_plotly(fig)

# --- carga de datos por stream ---
def load_stream_data(stream):
    if stream == "IBERA1":
        return pd.read_parquet("/home/spred/pno/test_monitoring/files/ccma_postproc_IBERA1_latest.parquet")
    elif stream == "IBERA2":
        return pd.read_parquet("/home/spred/pno/test_monitoring/files/ccma_postproc_IBERA2_latest.parquet")
    else:
        raise ValueError("Stream no reconocido")

# --- inicialización del dashboard ---
app = dash.Dash(__name__)
app.title = "Dashboard Skimo · OBNAME Viewer"

# Layout general
app.layout = html.Div([
    html.H2("Dashboard de Observaciones · IBERA Streams"),

    html.Div([
        html.Label("Selecciona stream:"),
        dcc.Tabs(id='stream-tab', value='IBERA1', children=[
            dcc.Tab(label='IBERA1', value='IBERA1'),
            dcc.Tab(label='IBERA2', value='IBERA2'),
        ])
    ], style={'marginBottom': '20px'}),

    html.Div([
        html.Label("Selecciona obname:"),
        dcc.Dropdown(id='obname-dropdown', placeholder="Selecciona obname")
    ], style={'width': '50%', 'marginBottom': '20px'}),

    dcc.Graph(id='bias-graph', style={'height': '85vh'})
])

# --- callbacks ---

@app.callback(
    Output('obname-dropdown', 'options'),
    Input('stream-tab', 'value')
)
def update_obname_list(stream):
    df = load_stream_data(stream)
    obnames = sorted(df["obname"].unique().tolist())
    return [{'label': ob, 'value': ob} for ob in obnames]


@app.callback(
    Output('bias-graph', 'figure'),
    Input('obname-dropdown', 'value'),
    Input('stream-tab', 'value')
)
def update_plot(obname, stream):
    if not obname:
        return {}
    df = load_stream_data(stream)

    # Ejecuta tu función y convierte el resultado a plotly
    fig, _ = plt.subplots()  # dummy para inicializar
    plot_obname_rows(df, obname)
    fig_plotly = plot_to_plotly(plt.gcf())
    plt.close()  # cierra figura matplotlib

    # Plotly ya tiene zoom y pan integrados
    return fig_plotly


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8060)

