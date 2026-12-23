-- Modelo relacional da base Olist, com nomes em português.
-- SQL padrão: roda no DuckDB (usado no projeto) e no PostgreSQL.
-- As tabelas são apagadas e recriadas a cada carga (filhas antes das mães).

DROP TABLE IF EXISTS avaliacoes;
DROP TABLE IF EXISTS pagamentos;
DROP TABLE IF EXISTS itens_pedido;
DROP TABLE IF EXISTS pedidos;
DROP TABLE IF EXISTS produtos;
DROP TABLE IF EXISTS vendedores;
DROP TABLE IF EXISTS clientes;

-- Um cliente pode ter vários id_cliente (um por pedido); quem identifica a pessoa
-- é o id_cliente_unico.
CREATE TABLE clientes (
    id_cliente        VARCHAR(32) PRIMARY KEY,
    id_cliente_unico  VARCHAR(32) NOT NULL,
    cep_prefixo       VARCHAR(5)  NOT NULL,
    cidade            VARCHAR(100) NOT NULL,
    uf                CHAR(2)     NOT NULL
);

CREATE TABLE vendedores (
    id_vendedor  VARCHAR(32) PRIMARY KEY,
    cep_prefixo  VARCHAR(5)  NOT NULL,
    cidade       VARCHAR(100) NOT NULL,
    uf           CHAR(2)     NOT NULL
);

CREATE TABLE produtos (
    id_produto  VARCHAR(32) PRIMARY KEY,
    categoria   VARCHAR(100),          -- 610 produtos vêm sem categoria
    peso_g      INTEGER
);

CREATE TABLE pedidos (
    id_pedido            VARCHAR(32) PRIMARY KEY,
    id_cliente           VARCHAR(32) NOT NULL REFERENCES clientes (id_cliente),
    status               VARCHAR(20) NOT NULL,
    comprado_em          TIMESTAMP   NOT NULL,
    aprovado_em          TIMESTAMP,
    enviado_em           TIMESTAMP,    -- entregue à transportadora
    entregue_em          TIMESTAMP,    -- entregue ao cliente
    entrega_prevista_em  TIMESTAMP   NOT NULL
);

-- Uma linha por unidade vendida: o mesmo produto comprado 2 vezes gera 2 itens.
CREATE TABLE itens_pedido (
    id_pedido    VARCHAR(32)   NOT NULL REFERENCES pedidos (id_pedido),
    item         INTEGER       NOT NULL,
    id_produto   VARCHAR(32)   NOT NULL REFERENCES produtos (id_produto),
    id_vendedor  VARCHAR(32)   NOT NULL REFERENCES vendedores (id_vendedor),
    preco        NUMERIC(10, 2) NOT NULL,
    frete        NUMERIC(10, 2) NOT NULL,
    PRIMARY KEY (id_pedido, item)
);

CREATE TABLE pagamentos (
    id_pedido  VARCHAR(32)   NOT NULL REFERENCES pedidos (id_pedido),
    sequencia  INTEGER       NOT NULL,
    tipo       VARCHAR(20)   NOT NULL,
    parcelas   INTEGER       NOT NULL,
    valor      NUMERIC(10, 2) NOT NULL,
    PRIMARY KEY (id_pedido, sequencia)
);

-- Alguns pedidos têm mais de uma avaliação; as consultas usam a mais recente.
CREATE TABLE avaliacoes (
    id_avaliacao   VARCHAR(32) NOT NULL,
    id_pedido      VARCHAR(32) NOT NULL REFERENCES pedidos (id_pedido),
    nota           INTEGER     NOT NULL CHECK (nota BETWEEN 1 AND 5),
    criada_em      TIMESTAMP   NOT NULL,
    respondida_em  TIMESTAMP,
    PRIMARY KEY (id_avaliacao, id_pedido)
);
