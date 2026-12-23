"""Testes do loader: leitura dos CSVs no formato da Olist e carga no DuckDB."""

import duckdb
import pandas as pd
import pytest

from src.load import TABELAS, carregar_tabelas, conectar, ler_csv, ler_todas

# Trechos no formato dos CSVs originais: aspas em alguns campos, colunas a mais
# que o loader deve descartar e CEP sem o zero à esquerda.
CSVS = {
    "olist_customers_dataset.csv": (
        "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state\n"
        "c1,u1,9790,sao bernardo do campo,SP\n"
        "c2,u1,26210,nova iguacu,RJ\n"
    ),
    "olist_sellers_dataset.csv": (
        "seller_id,seller_zip_code_prefix,seller_city,seller_state\n"
        "v1,1001,sao paulo,SP\n"
    ),
    "olist_products_dataset.csv": (
        '"product_id","product_category_name","product_name_lenght","product_weight_g"\n'
        '"p1",perfumaria,40,225\n'
        '"p2",,10,\n'
    ),
    "olist_orders_dataset.csv": (
        '"order_id","customer_id","order_status","order_purchase_timestamp","order_approved_at",'
        '"order_delivered_carrier_date","order_delivered_customer_date","order_estimated_delivery_date"\n'
        'o1,"c1",delivered,2017-10-02 10:56:33,2017-10-02 11:07:15,2017-10-04 19:55:00,'
        "2017-10-10 21:25:13,2017-10-18 00:00:00\n"
        'o2,"c2",canceled,2018-01-05 09:00:00,,,,2018-01-30 00:00:00\n'
    ),
    "olist_order_items_dataset.csv": (
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value\n"
        "o1,1,p1,v1,2017-10-06 11:07:15,58.90,13.29\n"
        "o1,2,p2,v1,2017-10-06 11:07:15,10.00,0.00\n"
    ),
    "olist_order_payments_dataset.csv": (
        "order_id,payment_sequential,payment_type,payment_installments,payment_value\n"
        "o1,1,credit_card,3,82.19\n"
    ),
    "olist_order_reviews_dataset.csv": (
        '"review_id","order_id","review_score","review_comment_title","review_comment_message",'
        '"review_creation_date","review_answer_timestamp"\n'
        '"r1","o1",4,,"chegou antes,\nmuito bom",2017-10-11 00:00:00,2017-10-12 03:05:13\n'
    ),
}


@pytest.fixture
def pasta_raw(tmp_path):
    """Pasta com os 7 CSVs de teste."""
    for nome, conteudo in CSVS.items():
        (tmp_path / nome).write_text(conteudo, encoding="utf-8")
    return tmp_path


@pytest.fixture
def conexao():
    banco = conectar(":memory:")
    yield banco
    banco.close()


def test_ler_csv_renomeia_e_descarta_colunas(pasta_raw):
    produtos = ler_csv(pasta_raw / "olist_products_dataset.csv", TABELAS["produtos"])

    assert list(produtos.columns) == ["id_produto", "categoria", "peso_g"]
    assert produtos["id_produto"].tolist() == ["p1", "p2"]
    assert pd.isna(produtos.loc[1, "categoria"])  # categoria vazia continua vazia


def test_ler_csv_converte_datas_e_mantem_vazias_como_nulas(pasta_raw):
    pedidos = ler_csv(pasta_raw / "olist_orders_dataset.csv", TABELAS["pedidos"])

    assert pedidos.loc[0, "entregue_em"] == pd.Timestamp("2017-10-10 21:25:13")
    assert pd.isna(pedidos.loc[1, "entregue_em"])  # pedido cancelado não foi entregue
    assert pd.api.types.is_datetime64_any_dtype(pedidos["entrega_prevista_em"])


def test_ler_csv_devolve_zero_a_esquerda_do_cep(pasta_raw):
    clientes = ler_csv(pasta_raw / "olist_customers_dataset.csv", TABELAS["clientes"])

    assert clientes["cep_prefixo"].tolist() == ["09790", "26210"]


def test_ler_csv_rejeita_data_fora_do_formato(tmp_path):
    caminho = tmp_path / "avaliacoes.csv"
    caminho.write_text(
        "review_id,order_id,review_score,review_creation_date,review_answer_timestamp\n"
        "r1,o1,5,11/10/2017,2017-10-12 03:05:13\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        ler_csv(caminho, TABELAS["avaliacoes"])


def test_carga_completa_com_comentario_em_varias_linhas(pasta_raw, conexao):
    carregar_tabelas(conexao, ler_todas(pasta_raw))

    contagens = {
        nome: conexao.execute(f"SELECT COUNT(*) FROM {nome}").fetchone()[0] for nome in TABELAS
    }
    assert contagens == {
        "clientes": 2,
        "vendedores": 1,
        "produtos": 2,
        "pedidos": 2,
        "itens_pedido": 2,
        "pagamentos": 1,
        "avaliacoes": 1,
    }
    preco, frete = conexao.execute(
        "SELECT SUM(preco), SUM(frete) FROM itens_pedido WHERE id_pedido = 'o1'"
    ).fetchone()
    assert (float(preco), float(frete)) == (68.90, 13.29)


def test_carga_repetida_nao_duplica_linhas(pasta_raw, conexao):
    tabelas = ler_todas(pasta_raw)
    carregar_tabelas(conexao, tabelas)
    carregar_tabelas(conexao, tabelas)

    assert conexao.execute("SELECT COUNT(*) FROM itens_pedido").fetchone()[0] == 2


def test_item_com_produto_inexistente_desfaz_a_carga(pasta_raw, conexao):
    tabelas = ler_todas(pasta_raw)
    carregar_tabelas(conexao, tabelas)
    tabelas["itens_pedido"].loc[1, "id_produto"] = "nao_existe"

    with pytest.raises(duckdb.ConstraintException):
        carregar_tabelas(conexao, tabelas)

    # O ROLLBACK devolve o banco ao estado da carga anterior, que estava correta.
    assert conexao.execute("SELECT COUNT(*) FROM itens_pedido").fetchone()[0] == 2
