"""Gráficos: lê os resultados das consultas em reports/ e salva PNGs em docs/."""

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera arquivos sem abrir janela

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

from src.analises import formatar_numero
from src.config import DIR_DOCS, DIR_REPORTS, configurar_log

logger = logging.getLogger(__name__)

FONTE = "Fonte: Olist, Brazilian E-Commerce Public Dataset (pedidos entregues, set/2016 a ago/2018)."
COR_PRINCIPAL = "#1f4e79"
COR_DESTAQUE = "#c0392b"
COR_NEUTRA = "#9e9e9e"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def ler_report(nome: str) -> pd.DataFrame:
    """Lê um CSV de reports/, avisando qual script rodar se ele não existir."""
    caminho = DIR_REPORTS / f"{nome}.csv"
    if not caminho.exists():
        raise FileNotFoundError(f"{caminho} não existe. Rode antes: python -m src.analises")
    return pd.read_csv(caminho)


def salvar(figura: plt.Figure, nome: str) -> Path:
    """Adiciona a fonte no rodapé, salva o PNG em docs/ e fecha a figura."""
    figura.text(0.01, 0.01, FONTE, fontsize=8, color="#555555")
    DIR_DOCS.mkdir(parents=True, exist_ok=True)
    caminho = DIR_DOCS / f"{nome}.png"
    figura.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(figura)
    logger.info("Gráfico salvo: %s", caminho.name)
    return caminho


def grafico_nota_vs_atraso(notas: pd.DataFrame) -> Path:
    """Nota média por faixa de atraso, com o % de notas 1 ou 2 em cada barra."""
    faixas = notas[notas["faixa"] != "Todos os atrasados"]
    cores = [COR_PRINCIPAL] + [COR_DESTAQUE] * (len(faixas) - 1)
    figura, eixo = plt.subplots(figsize=(11, 5.5))
    barras = eixo.bar(faixas["faixa"], faixas["nota_media"], color=cores)
    rotulos = [
        f"nota {formatar_numero(nota, 2)}\n{formatar_numero(pct, 1)}% deram 1 ou 2\n"
        f"({formatar_numero(pedidos)} pedidos)"
        for nota, pct, pedidos in zip(faixas["nota_media"], faixas["pct_nota_1_ou_2"], faixas["pedidos"])
    ]
    eixo.bar_label(barras, labels=rotulos, padding=4, fontsize=9)
    eixo.set_title("Nota média da avaliação por atraso na entrega", fontsize=14, loc="left")
    eixo.set_ylabel("Nota média (1 a 5)")
    eixo.set_ylim(0, 5.9)
    eixo.tick_params(axis="x", labelsize=9)
    eixo.spines[["top", "right"]].set_visible(False)
    return salvar(figura, "01_nota_vs_atraso")


def grafico_receita_mensal(receita: pd.DataFrame) -> Path:
    """Receita mensal em barras, com o mês de maior receita em destaque."""
    datas = pd.to_datetime(receita["mes"])
    rotulos = [f"{MESES[data.month - 1]}/{data.strftime('%y')}" for data in datas]
    maior = receita["receita"].idxmax()
    cores = [COR_DESTAQUE if i == maior else COR_PRINCIPAL for i in receita.index]
    figura, eixo = plt.subplots(figsize=(12, 5.5))
    eixo.bar(rotulos, receita["receita"] / 1000, color=cores)
    eixo.annotate(
        f"{rotulos[maior]}: R$ {formatar_numero(receita.loc[maior, 'receita'] / 1000)} mil",
        xy=(maior, receita.loc[maior, "receita"] / 1000),
        xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9, color=COR_DESTAQUE,
    )
    eixo.set_title("Receita mensal dos pedidos entregues (produtos, sem frete)", fontsize=14, loc="left")
    eixo.set_ylabel("R$ mil")
    eixo.yaxis.set_major_formatter(FuncFormatter(lambda valor, _: formatar_numero(valor)))
    eixo.tick_params(axis="x", labelsize=8, rotation=45)
    figura.subplots_adjust(bottom=0.2)  # espaço para os meses inclinados não cobrirem a fonte
    eixo.grid(axis="y", alpha=0.3)
    eixo.spines[["top", "right"]].set_visible(False)
    return salvar(figura, "02_receita_mensal")


def grafico_atraso_por_uf(atraso: pd.DataFrame) -> Path:
    """Percentual de pedidos atrasados por UF do cliente, com o RJ em destaque."""
    atraso = atraso.sort_values("pct_atrasados")
    cores = [COR_DESTAQUE if uf == "RJ" else COR_PRINCIPAL for uf in atraso["uf"]]
    figura, eixo = plt.subplots(figsize=(9, 8))
    barras = eixo.barh(atraso["uf"], atraso["pct_atrasados"], color=cores)
    eixo.bar_label(barras, labels=[f"{formatar_numero(pct, 1)}%" for pct in atraso["pct_atrasados"]],
                   padding=3, fontsize=8)
    eixo.set_title("Pedidos entregues depois da data prevista, por UF do cliente",
                   fontsize=13, loc="left")
    eixo.set_xlabel("% dos pedidos entregues")
    eixo.tick_params(axis="y", labelsize=9)
    eixo.set_xlim(right=atraso["pct_atrasados"].max() * 1.15)
    eixo.spines[["top", "right"]].set_visible(False)
    return salvar(figura, "03_atraso_por_uf")


def grafico_rfm(rfm: pd.DataFrame) -> Path:
    """Para cada segmento RFM, a fatia dos clientes ao lado da fatia da receita."""
    rfm = rfm.sort_values("pct_receita")
    posicoes = range(len(rfm))
    altura = 0.4
    figura, eixo = plt.subplots(figsize=(11, 6))
    b_clientes = eixo.barh([p + altura / 2 for p in posicoes], rfm["pct_clientes"], height=altura,
                           color=COR_NEUTRA, label="% dos clientes")
    b_receita = eixo.barh([p - altura / 2 for p in posicoes], rfm["pct_receita"], height=altura,
                          color=COR_PRINCIPAL, label="% da receita")
    for barras, coluna in ((b_clientes, "pct_clientes"), (b_receita, "pct_receita")):
        eixo.bar_label(barras, labels=[f"{formatar_numero(v, 1)}%" for v in rfm[coluna]],
                       padding=3, fontsize=8)
    eixo.set_yticks(list(posicoes), rfm["segmento"])
    eixo.set_title("Segmentos RFM: fatia dos clientes e fatia da receita", fontsize=14, loc="left")
    eixo.set_xlabel("%")
    eixo.legend(frameon=False, loc="lower right")
    eixo.spines[["top", "right"]].set_visible(False)
    return salvar(figura, "04_segmentos_rfm")


def main() -> None:
    """Gera os quatro gráficos a partir dos CSVs das consultas."""
    configurar_log()
    grafico_nota_vs_atraso(ler_report("05_nota_vs_atraso"))
    grafico_receita_mensal(ler_report("01_receita_mensal"))
    grafico_atraso_por_uf(ler_report("04_atraso_por_uf"))
    grafico_rfm(ler_report("08_segmentacao_rfm"))


if __name__ == "__main__":
    main()
