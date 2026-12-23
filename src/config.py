"""Configurações do projeto: caminhos, fonte dos dados e arquivos usados."""

import logging
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_RAW = RAIZ / "data" / "raw"
DIR_SQL = RAIZ / "sql"
DIR_CONSULTAS = DIR_SQL / "consultas"
DIR_REPORTS = RAIZ / "reports"
DIR_DOCS = RAIZ / "docs"
CAMINHO_BANCO = RAIZ / "data" / "olist.duckdb"

# Base original: "Brazilian E-Commerce Public Dataset by Olist", publicada no Kaggle
# (https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), que exige login.
# Os mesmos CSVs estão no repositório público da própria Olist no GitHub. A URL fixa
# o commit para que o download seja sempre o mesmo arquivo.
COMMIT_OLIST = "d9e49802f3e92d09ee94ab9ccc5e457f207a8959"
URL_BASE_OLIST = (
    f"https://raw.githubusercontent.com/olist/work-at-olist-data/{COMMIT_OLIST}/datasets"
)

# Arquivos usados. O de geolocalização (61 MB) fica de fora: nenhuma pergunta precisa dele.
ARQUIVOS_OLIST = [
    "olist_customers_dataset.csv",
    "olist_sellers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
]


def configurar_log() -> None:
    """Configura o logging do pipeline (hora, nível e mensagem)."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
