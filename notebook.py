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

    from trendtropics.parser import TermStats, PaperCollection

    return PaperCollection, Path, TermStats, asdict, go, pl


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
    return (AFTER_CHATGPT,)


@app.cell
def _(AFTER_CHATGPT, PaperCollection, Path, TermStats):
    termstats: list[TermStats]

    col = PaperCollection.from_folder(Path('workdir/after'))
    ts_list = col.calc_stats(AFTER_CHATGPT)
    ts_list
    return (ts_list,)


@app.cell
def _(asdict, go, pl, ts_list):
    df = pl.DataFrame([asdict(ts) for ts in ts_list])

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=df['term'],
        y=df['importance'],
        name='Importance',
        yaxis='y',
        offsetgroup='importance',
    ))

    fig.add_trace(go.Bar(
        x=df['term'],
        y=df['popularity'],
        name='Popularity',
        yaxis='y2',
        offsetgroup='popularity',
    ))

    fig.update_layout(
        barmode='group',
        yaxis=dict(title='Importance', side='left'),
        yaxis2=dict(
            title='Popularity',
            overlaying='y',
            side='right',
            showgrid=False,
        ),
    )

    fig.show()
    return


if __name__ == "__main__":
    app.run()
