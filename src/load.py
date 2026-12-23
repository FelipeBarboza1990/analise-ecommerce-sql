"""Carga: lê os CSVs da Olist, padroniza nomes e tipos e grava no DuckDB."""

import logging
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from src.config import CAMINHO_BANCO, DIR_RAW, DIR_SQL, configurar_log

logger = logging.getLogger(__name__)

FORMATO_DATA = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class Tabela:
    """Como um CSV da Olist vira uma tabela do banco."""

    arquivo: str
    colunas: dict[str, str]  # coluna no CSV -> coluna no banco
    datas: tuple[str, ...] = ()  # colunas (já renomeadas) com data e hora
    ceps: tuple[str, ...] = ()  # prefixos de CEP que perderam o zero à esquerda


# Ordem de carga: tabelas mães antes das filhas, por causa das chaves estrangeiras.
TABELAS = {
    "clientes": Tabela(
        "olist_customers_dataset.csv",
        {
            "customer_id": "id_cliente",
            "customer_unique_id": "id_cliente_unico",
            "customer_zip_code_prefix": "cep_prefixo",
            "customer_city": "cidade",
            "customer_state": "uf",
        },
        ceps=("cep_prefixo",),
    ),
    "vendedores": Tabela(
        "olist_sellers_dataset.csv",
        {
            "seller_id": "id_vendedor",
            "seller_zip_code_prefix": "cep_prefixo",
            "seller_city": "cidade",
            "seller_state": "uf",
        },
        ceps=("cep_prefixo",),
    ),
    "produtos": Tabela(
        "olist_products_dataset.csv",
        {
            "product_id": "id_produto",
            "product_category_name": "categoria",
            "product_weight_g": "peso_g",
        },
    ),
    "pedidos": Tabela(
        "olist_orders_dataset.csv",
        {
            "order_id": "id_pedido",
            "customer_id": "id_cliente",
            "order_status": "status",
            "order_purchase_timestamp": "comprado_em",
            "order_approved_at": "aprovado_em",
            "order_delivered_carrier_date": "enviado_em",
            "order_delivered_customer_date": "entregue_em",
            "order_estimated_delivery_date": "entrega_prevista_em",
        },
        datas=("comprado_em", "aprovado_em", "enviado_em", "entregue_em", "entrega_prevista_em"),
    ),
    "itens_pedido": Tabela(
        "olist_order_items_dataset.csv",
        {
            "order_id": "id_pedido",
            "order_item_id": "item",
            "product_id": "id_produto",
            "seller_id": "id_vendedor",
            "price": "preco",
            "freight_value": "frete",
        },
    ),
    "pagamentos": Tabela(
        "olist_order_payments_dataset.csv",
        {
            "order_id": "id_pedido",
            "payment_sequential": "sequencia",
            "payment_type": "tipo",
            "payment_installments": "parcelas",
            "payment_value": "valor",
        },
    ),
    "avaliacoes": Tabela(
        "olist_order_reviews_dataset.csv",
        {
            "review_id": "id_avaliacao",
            "order_id": "id_pedido",
            "review_score": "nota",
            "review_creation_date": "criada_em",
            "review_answer_timestamp": "respondida_em",
        },
        datas=("criada_em", "respondida_em"),
    ),
}


def ler_csv(caminho: Path, tabela: Tabela) -> pd.DataFrame:
    """Lê só as colunas usadas, renomeia para português e converte datas e CEPs."""
    if not caminho.exists():
        raise FileNotFoundError(f"{caminho} não existe. Rode antes: python -m src.extract")
    # Ids são hashes: lidos sempre como texto, mesmo que algum pareça número.
    tipos_texto = {
        original: "string" for original, novo in tabela.colunas.items() if novo.startswith("id_")
    }
    dados = pd.read_csv(caminho, usecols=list(tabela.colunas), dtype=tipos_texto)
    dados = dados.rename(columns=tabela.colunas)[list(tabela.colunas.values())]

    for coluna in tabela.datas:
        # Formato fixo: uma data fora do padrão deve parar a carga, não virar nula.
        dados[coluna] = pd.to_datetime(dados[coluna], format=FORMATO_DATA)
    for coluna in tabela.ceps:
        dados[coluna] = dados[coluna].astype(int).astype(str).str.zfill(5)
    return dados


def ler_todas(diretorio: Path = DIR_RAW) -> dict[str, pd.DataFrame]:
    """Lê os 7 CSVs de `diretorio`."""
    return {nome: ler_csv(diretorio / tabela.arquivo, tabela) for nome, tabela in TABELAS.items()}


def conectar(caminho: Path | str) -> duckdb.DuckDBPyConnection:
    """Abre (ou cria) o banco DuckDB. Use ':memory:' para um banco temporário."""
    return duckdb.connect(str(caminho))


def carregar_tabelas(
    conexao: duckdb.DuckDBPyConnection,
    tabelas: dict[str, pd.DataFrame],
    caminho_schema: Path = DIR_SQL / "schema.sql",
) -> None:
    """Recria o schema e insere as tabelas em ordem, em uma única transação."""
    conexao.execute("BEGIN TRANSACTION")
    try:
        conexao.execute(caminho_schema.read_text(encoding="utf-8"))
        for nome in TABELAS:
            conexao.register("dados_csv", tabelas[nome])
            conexao.execute(f"INSERT INTO {nome} BY NAME SELECT * FROM dados_csv")
            conexao.unregister("dados_csv")
            logger.info("Carregada %s (%d linhas)", nome, len(tabelas[nome]))
        conexao.execute("COMMIT")
    except Exception:
        conexao.execute("ROLLBACK")
        raise


def main() -> None:
    """Carrega data/raw/*.csv em data/olist.duckdb."""
    configurar_log()
    tabelas = ler_todas()
    # Recria o arquivo do zero: o DuckDB não devolve ao disco o espaço de tabelas apagadas.
    CAMINHO_BANCO.unlink(missing_ok=True)
    conexao = conectar(CAMINHO_BANCO)
    try:
        carregar_tabelas(conexao, tabelas)
    finally:
        conexao.close()
    logger.info("Banco pronto em %s", CAMINHO_BANCO)


if __name__ == "__main__":
    main()
