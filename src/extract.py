"""Extração: baixa os CSVs da base pública da Olist para data/raw."""

import logging
import time
from pathlib import Path

import requests

from src.config import ARQUIVOS_OLIST, DIR_RAW, URL_BASE_OLIST, configurar_log

logger = logging.getLogger(__name__)


def baixar_arquivo(url: str, destino: Path, tentativas: int = 3) -> Path:
    """Baixa `url` para `destino`, tentando de novo se a resposta vier vazia ou falhar."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(url, timeout=120)
            resposta.raise_for_status()
            if not resposta.content:
                raise ValueError("resposta vazia (0 bytes)")
            destino.write_bytes(resposta.content)
            logger.info("Baixado %s (%d KB)", destino.name, len(resposta.content) // 1024)
            return destino
        except (requests.RequestException, ValueError) as erro:
            logger.warning("Tentativa %d/%d falhou para %s: %s", tentativa, tentativas, url, erro)
            if tentativa < tentativas:
                time.sleep(2 * tentativa)
    raise RuntimeError(f"Não foi possível baixar {url} após {tentativas} tentativas")


def main() -> None:
    """Baixa os 7 CSVs usados no projeto."""
    configurar_log()
    for arquivo in ARQUIVOS_OLIST:
        baixar_arquivo(f"{URL_BASE_OLIST}/{arquivo}", DIR_RAW / arquivo)


if __name__ == "__main__":
    main()
