import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell
def _():
    from dataclasses import asdict
    from pathlib import Path

    import polars as pl
    import plotly.express as px
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    from trendtropics.parser import PaperCollection

    return PaperCollection, Path, asdict, go, make_subplots, pl


@app.cell
def _():
    BEFORE_CHATGPT = [
        ["estereótipo", "estereotipação", "diagnóstico cognitivo", "avaliação diagnóstica", "avaliação cognitiva", "perfil psicológico"],
        ["conteúdo adaptativo", "conteúdos adaptativos"],
        ["hipertexto", "hipertextos", "hipermídia", "hipermídias", "HTML"],
        ["estilo de aprendizagem", ("EA", "estilo de aprendizagem"), ("EA", "estilos de aprendizagem"), "estilos de aprendizagem"],
        ["detecção de emoção", "detecção de emoções"],
    ]

    AFTER_CHATGPT = [
        ["geração", "gerar", "geradas", "gerados", "gerador, geradora"],
        ["correções automatizadas", "correção automatizada", "correções automáticas", "correção automática"],
        ["feedback", "feedbacks"],
        ["mediação", "mediar", "mediador", "mediadores"],
        ["avaliação", "avaliações"],
    ]
    return AFTER_CHATGPT, BEFORE_CHATGPT


@app.cell
def _(AFTER_CHATGPT, BEFORE_CHATGPT, PaperCollection, Path, asdict, pl):
    _col = PaperCollection.from_folder(Path('workdir/before'))
    _ts_list = _col.calc_stats([
        *BEFORE_CHATGPT,
        *AFTER_CHATGPT
    ])
    BEFORE_DF = (
        pl.DataFrame([asdict(ts) for ts in _ts_list])
        .with_columns(
            epoch = pl.lit('Before ChatGPT'),
        )
    )
    BEFORE_DF
    return (BEFORE_DF,)


@app.cell
def _(AFTER_CHATGPT, BEFORE_CHATGPT, PaperCollection, Path, asdict, pl):
    _col = PaperCollection.from_folder(Path('workdir/after'))
    _ts_list = _col.calc_stats([
        *BEFORE_CHATGPT,
        *AFTER_CHATGPT
    ])
    AFTER_DF = (
        pl.DataFrame([asdict(ts) for ts in _ts_list])
        .with_columns(
            epoch = pl.lit('After ChatGPT'),
        )
    )
    AFTER_DF
    return (AFTER_DF,)


@app.cell
def _(AFTER_DF, BEFORE_DF, go, make_subplots, pl):
    df = pl.concat([BEFORE_DF, AFTER_DF])

    epochs = df['epoch'].unique().to_list()

    _fig = make_subplots(
        rows=len(epochs),
        cols=1,
        shared_yaxes=True,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=[str(e) for e in epochs],
        specs=[[{'secondary_y': True}] for _ in epochs],
    )

    for i, epoch in enumerate(epochs, 1):
        subset = df.filter(pl.col('epoch') == epoch)

        _fig.add_trace(
            go.Bar(
                x=subset['term'],
                y=subset['importance'],
                name='Importância',
                marker_color='#636EFA',
                offsetgroup='importance',
                showlegend=(i == 1),
            ),
            row=i, col=1, secondary_y=False,
        )

        _fig.add_trace(
            go.Bar(
                x=subset['term'],
                y=subset['popularity'],
                name='Popularidade',
                marker_color='#EF553B',
                offsetgroup='popularity',
                showlegend=(i == 1),
            ),
            row=i, col=1, secondary_y=True,
        )

    _fig.update_layout(
        barmode='group',
        height=350 * len(epochs),
    )

    for i in range(1, len(epochs) + 1):
        _fig.update_yaxes(title_text='Importância', row=i, col=1, secondary_y=False)
        _fig.update_yaxes(title_text='Popularidade', row=i, col=1, secondary_y=True, showgrid=False,)

    _fig.show()
    return


if __name__ == "__main__":
    app.run()
