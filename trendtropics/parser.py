from __future__ import annotations

import unicodedata
from base64 import b64decode
from collections import defaultdict
from dataclasses import dataclass, field
from logging import getLogger
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

import textract
import regex as re

from .misc import TrendTropicsException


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



logger = getLogger(__name__)


#
# Ao encontrar qualquer seção destas, o documento será truncado.
#
RE_TRUNCATE_SECTIONS_LIST = [
    re.compile(r'^((\d\.?)?\s*)?\s*' + expr + r'\s*$', re.IGNORECASE | re.MULTILINE)
    for expr in [
        'Declaração sobre uso de Inteligência Artificial',
        'Declaração sobre o uso de Inteligência Artificial',
        'Uso de Inteligência Artificial',
        'Transparência no uso de IA',
        'Agradecimentos',
        'Referências',
        'Referências Bibliográficas',
        'Referenciais',
        'References',
        'Referencias'
    ]
]

#
# Se encontrar qualquer string destas, a mesma será apagada.
#
RE_HEADER_LIST = [
    re.compile(r'Anais do Simpósio Brasileiro de Informática na Educação \(SBIE .*\)'),
    re.compile(r'.*Congresso Brasileiro de Informática na Educação \(CBIE .*\)'),
    re.compile(r'.*Simpósio Brasileiro de Informática na Educação \(SBIE .*\)'),
]
RE_FOOTER = re.compile(r'DOI:\s*(.*sbie.(20\d\d).*)\n*.*', re.IGNORECASE)


@dataclass(frozen=True)
class TermFreq:
    """Associa a frequência de um termo num artigo."""
    
    term: str
    freq: float
    count: int
    year: int
    doi: str

    def __repr__(self):
        return f'<TermFreq: "{self.term}", freq={self.freq:.2e}, {self.doi}>'


@dataclass(frozen=True)
class Paper:
    """Representação de um artigo e seu conteúdo extraído."""

    doi: str
    year: int
    contents: str
    pdf_path: Path = field(hash=False, compare=False)
    
    def __repr__(self):
        return f'<Paper: {self.doi}, {self.pdf_path.name}>'

    @classmethod
    def from_base64(cls, contents: str) -> Paper:
        _, encoded = contents.split(',', 1)
        data = b64decode(encoded)
        with NamedTemporaryFile(suffix='.pdf') as tmp:
            tmp.write(data)
            tmp.flush()
            return cls.from_pdf(Path(tmp.name))

    @classmethod
    def from_pdf(cls, pdf_path: Path) -> Paper:

        logger.info(f"Decoding PDF {pdf_path!s}.")
        doc: str = textract.process(pdf_path).decode()
        doc = unicodedata.normalize("NFC", doc)
        
        stop = False
        all_pages: list[str] = []
        for ix, page in enumerate(doc.split("\n\n\x0c")):
            
            # Pula a primeira página.
            if ix == 0:
                match = next(RE_FOOTER.finditer(page))
                doi = match.group(1).strip()
                year = int(match.group(2).strip())
                continue
            
            # Todas as páginas:
            # Remove cabeçalho e rodapé do congresso, se presentes.
            len_before = len(page)
            for re_header in RE_HEADER_LIST:
                page = re_header.sub("", page).strip()
            len_after = len(page)
            page = RE_FOOTER.sub("", page)
            if len_before == len_after: 
                logger.warning(
                    f"Failed to crop header and/or footer from PDF {doi} at page {ix+1}."
                )
            
            # Fim do artigo:
            # Detecta o início da primeira seção que será truncada, se houver
            truncate = None
            for truncate_pattern in RE_TRUNCATE_SECTIONS_LIST:
                try:
                    match = next(truncate_pattern.finditer(page))
                except StopIteration:
                    continue
                if truncate is None:
                    truncate = match.start()
                elif truncate > match.start():
                    truncate = match.start()
            # Trunca a página.
            if truncate is not None:
                page = page[:truncate]

            # Remove hifenação:
            # Aumenta acertos, suponho errar menos
            page = re.sub(r"-\n", "", page)

            # Remove símbolos
            page = re.sub(r"[.,;:\(\)\s]", " ", page)
            page = re.sub(r"\s\s+", " ", page)

            # Salva a página.
            page = page.strip().lower()
            all_pages.append(page)

            # Já que chegou ao fim, pare a leitura
            if truncate is not None:
                stop = True
                break

        if not stop:
            raise TrendTropicsException(f"Ending section not detected in {doi} (eg. references).")

        return cls(
            doi=doi,
            year=year,
            contents=" ".join(all_pages),
            pdf_path=pdf_path,
        )

    def calc_frequencies(self, terms: list[list[str]]) -> list[TermFreq]:
        """Calcula frequências a partir de listas de sinônimos (listas de lista)."""
        
        logger.info(f'Extracting frequencies from {self!r}')
        records = []
        contents = self.contents.lower()
        for syns_set in terms:
            count = 0
            for s in syns_set:
                if isinstance(s, tuple):
                    acronym, syn = s
                    if not contents.count(f"{syn} {acronym}".lower()):
                        continue
                    syn = acronym
                elif isinstance(s, str):
                    syn = s
                else:
                    raise TrendTropicsException(f"Unexpected term {syns_set}/{s}")
                count += contents.count(syn.lower())
            freq = count / len(self.contents)
            if isinstance(syns_set[0], tuple):
                term, _ = syns_set[0]
            else:
                term = syns_set[0]
            records.append(TermFreq(
                term, freq, count, self.year, self.doi
            ))
        return records


@dataclass
class TermStats:
    term: str
    importance: float
    popularity: float

    def __repr__(self):
        return f'<TermStats: "{self.term}", importance={self.importance:.2e}, popularity={self.popularity:.2e}>'


@dataclass
class PaperCollection:

    papers: list[Paper]
    folder: Path | None

    def __repr__(self):
        if self.folder:
            if str(self.folder.resolve()) == '/':
                folder = '/'
            else:
                folder = '.../' + self.folder.name
            return f"<PaperCollection: {folder}, N={len(self.papers)}>"
        else:
            return f"<PaperCollection: N={len(self.papers)}>"
    
    @classmethod
    def from_folder(cls, folder: Path) -> PaperCollection:
        paper_list = []
        for pdf_path in folder.glob('*.pdf'):
            paper = Paper.from_pdf(pdf_path)
            paper_list.append(paper)
        return PaperCollection(
            papers=paper_list,
            folder=folder,
        )
    
    @classmethod
    def from_list(cls, paper_list: list[Paper]) -> PaperCollection:
        cls(papers=paper_list.copy())
    
    def calc_stats(self, terms: list[list[str]]) -> list[TermStats]:
        freq_sum = defaultdict(float)
        nonzero_papers = defaultdict(float)

        ts_list = []

        for paper in self.papers:
            for ts in paper.calc_frequencies(terms):
                freq_sum[ts.term] += ts.freq
                if ts.freq > 0:
                    nonzero_papers[ts.term] += 1
        
        for term in freq_sum:
            nz = nonzero_papers[term]
            freq = freq_sum[term]

            if nz == 0:
                importance = 0.0
                popularity = 0.0
            else:
                importance = freq / nz
                popularity = nz / len(self.papers)

            ts_list.append(
                TermStats(
                    term,
                    importance,
                    popularity
                )
            )
        return ts_list

