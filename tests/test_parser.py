from pathlib import Path

from trendtropics.parser import (
    Paper,
    PaperCollection,
)

TESTS_ROOT = Path(__file__).parent

def test_parse_frequencies():

    pdf = TESTS_ROOT / 'ProblemasDeParsons.pdf'
    paper = Paper.from_pdf(pdf)
    assert paper.year == 2026
    assert paper.doi == '10.5753/sbie.2026.27469'
    assert 'revisão sistemática da literatura rsl sobre pp consolidando evidências' in paper.contents

    (tf_aspectos, tf_rsl) = paper.calc_frequencies([
        ["aspectos", "aspectos metacognitivos"],
        [("RSL", "revisão sistemática da literatura")]
    ])

    assert tf_aspectos.count == 6
    assert repr(tf_aspectos) == '<TermFreq: "aspectos", freq=1.84e-04, 10.5753/sbie.2026.27469>'

    assert tf_rsl.count == 28
    assert repr(tf_rsl) == '<TermFreq: "RSL", freq=8.58e-04, 10.5753/sbie.2026.27469>'


def test_collect_stats():
    
    papers = PaperCollection.from_folder(TESTS_ROOT)
    assert repr(papers) == '<PaperCollection: .../tests, N=2>'

    (tfc_gerar, tfc_autoreg, tfc_pokemon) = papers.calc_stats([
        ["gerar"],
        ["autorregulação da aprendizagem"],
        ["pokemon"]
    ])

    assert repr(tfc_gerar) == '<TermStats: "gerar", importance=7.51e-05, popularity=1.00e+00>'
    assert repr(tfc_autoreg) == '<TermStats: "autorregulação da aprendizagem", importance=1.33e-04, popularity=5.00e-01>'
    assert repr(tfc_pokemon) == '<TermStats: "pokemon", importance=0.00e+00, popularity=0.00e+00>'

    paper_AURA = Paper.from_pdf(TESTS_ROOT / 'AURA.pdf')
    paper_PP = Paper.from_pdf(TESTS_ROOT / 'ProblemasDeParsons.pdf')

    (tf_gerar_aura) = paper_AURA.calc_frequencies([['gerar']])
    (tf_gerar_pp) = paper_PP.calc_frequencies([['gerar']])

    importance = tfc_gerar.importance
    expected_importance = (tf_gerar_aura[0].freq + tf_gerar_pp[0].freq) / 2
    assert f'{importance:.2e}' == f'{expected_importance:.2e}'
