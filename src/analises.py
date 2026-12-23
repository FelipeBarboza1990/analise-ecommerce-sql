"""Executa cada consulta de sql/consultas/ e salva o resultado em reports/ (Markdown e CSV)."""

import logging
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from src.config import CAMINHO_BANCO, DIR_CONSULTAS, DIR_REPORTS, configurar_log
from src.load import conectar

logger = logging.getLogger(__name__)

PREFIXO_PERGUNTA = "-- Pergunta:"


@dataclass(frozen=True)
class Consulta:
    """Uma pergunta de negócio: nome do arquivo, pergunta (do cabeçalho) e SQL."""

    nome: str
    pergunta: str
    sql: str


def ler_consulta(caminho: Path) -> Consulta:
    """Lê um arquivo .sql; a pergunta vem da linha '-- Pergunta: ...' do cabeçalho."""
    sql = caminho.read_text(encoding="utf-8")
    for linha in sql.splitlines():
        if linha.startswith(PREFIXO_PERGUNTA):
            return Consulta(caminho.stem, linha.removeprefix(PREFIXO_PERGUNTA).strip(), sql)
    raise ValueError(f"{caminho.name} não tem a linha '{PREFIXO_PERGUNTA}' no cabeçalho")


def ler_consultas(diretorio: Path = DIR_CONSULTAS) -> list[Consulta]:
    """Lê todas as consultas, na ordem do número no nome do arquivo."""
    return [ler_consulta(caminho) for caminho in sorted(diretorio.glob("*.sql"))]


def executar(conexao: duckdb.DuckDBPyConnection, consulta: Consulta) -> pd.DataFrame:
    """Roda a consulta e devolve o resultado como DataFrame."""
    return conexao.execute(consulta.sql).df()


def formatar_numero(valor: float, casas: int = 0) -> str:
    """Formata no padrão brasileiro: 1.234.567 ou 4,09."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def casas_decimais(coluna: pd.Series) -> int:
    """Menor número de casas (0, 1 ou 2) que mostra todos os valores da coluna sem perder nada."""
    valores = coluna.dropna()
    for casas in (0, 1):
        if ((valores - valores.round(casas)).abs() < 1e-9).all():
            return casas
    return 2


def formatar_coluna(coluna: pd.Series) -> list[str]:
    """Converte uma coluna em texto: números no padrão brasileiro, datas em AAAA-MM-DD."""
    if pd.api.types.is_datetime64_any_dtype(coluna):
        return [valor.strftime("%Y-%m-%d") if pd.notna(valor) else "" for valor in coluna]
    if pd.api.types.is_numeric_dtype(coluna):
        casas = casas_decimais(coluna)
        return [formatar_numero(valor, casas) if pd.notna(valor) else "" for valor in coluna]
    return ["" if pd.isna(valor) else str(valor) for valor in coluna]


def tabela_markdown(resultado: pd.DataFrame) -> str:
    """Monta uma tabela Markdown; colunas numéricas ficam alinhadas à direita."""
    colunas = {nome: formatar_coluna(resultado[nome]) for nome in resultado.columns}
    alinhamento = [
        "---:" if pd.api.types.is_numeric_dtype(resultado[nome]) else "---"
        for nome in resultado.columns
    ]
    linhas = [
        "| " + " | ".join(resultado.columns) + " |",
        "| " + " | ".join(alinhamento) + " |",
    ]
    for i in range(len(resultado)):
        linhas.append("| " + " | ".join(colunas[nome][i] for nome in resultado.columns) + " |")
    return "\n".join(linhas)


def montar_relatorio(consulta: Consulta, resultado: pd.DataFrame) -> str:
    """Texto do reports/<nome>.md: pergunta, link para o SQL e tabela com o resultado."""
    return (
        f"# {consulta.pergunta}\n\n"
        f"Consulta: [`sql/consultas/{consulta.nome}.sql`](../sql/consultas/{consulta.nome}.sql)\n\n"
        f"{tabela_markdown(resultado)}\n"
    )


def executar_todas(
    conexao: duckdb.DuckDBPyConnection, consultas: list[Consulta], destino: Path
) -> dict[str, pd.DataFrame]:
    """Roda cada consulta e grava <nome>.md e <nome>.csv em `destino`."""
    destino.mkdir(parents=True, exist_ok=True)
    resultados = {}
    for consulta in consultas:
        resultado = executar(conexao, consulta)
        (destino / f"{consulta.nome}.md").write_text(
            montar_relatorio(consulta, resultado), encoding="utf-8"
        )
        resultado.to_csv(destino / f"{consulta.nome}.csv", index=False, encoding="utf-8")
        resultados[consulta.nome] = resultado
        logger.info("%s: %d linhas", consulta.nome, len(resultado))
    return resultados


def main() -> None:
    """Executa as consultas sobre data/olist.duckdb."""
    configurar_log()
    if not CAMINHO_BANCO.exists():
        raise FileNotFoundError(f"{CAMINHO_BANCO} não existe. Rode antes: python -m src.load")
    conexao = conectar(CAMINHO_BANCO)
    try:
        executar_todas(conexao, ler_consultas(), DIR_REPORTS)
    finally:
        conexao.close()


if __name__ == "__main__":
    main()
