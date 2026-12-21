#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
carga_staging_prf.py
=====================

Script de ETL (Extract-Transform-Load) responsável por ler múltiplos arquivos
CSV de acidentes da Polícia Rodoviária Federal (PRF) - dados agregados por
pessoa, a partir do dicionário de variáveis de 2017 - tratá-los e carregá-los
em uma tabela de staging (`staging_acidentes_pessoa`) em um banco PostgreSQL.

Autor: Claude + (GRUPO: Kauã Teles, Érico Pires, João Everthon, Maria Alicia, Júlio Cesar)
"""

from __future__ import annotations

import io
import logging
import os
import sys
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# --------------------------------------------------------------------------- #
# 1. CONFIGURAÇÃO CENTRALIZADA (via variáveis de ambiente, com fallback)
# --------------------------------------------------------------------------- #
#Por questões de segurança utilizar nome e senha genéricos no github -> fazer a troca local do DB_USER e DB_PASS
@dataclass(frozen=True)
class DBConfig:
    host: str = os.getenv("DB_HOST", "localhost") #ambiente local
    port: str = os.getenv("DB_PORT", "5432") #porta padrão do Postgresql
    name: str = os.getenv("DB_NAME", "db_prf_multa_acidente")
    user: str = os.getenv("DB_USER", "user")
    password: str = os.getenv("DB_PASS", "admin") 

    @property
    def sqlalchemy_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.name}"
        )


# Diretório contendo os arquivos CSV a serem processados.
# Pode ser sobrescrito via variável de ambiente CSV_DIR ou argumento de linha
# de comando (ver bloco __main__).
DEFAULT_CSV_DIR = os.getenv("CSV_DIR", "./dados_prf")

# Tamanho do lote de leitura (linhas) para arquivos grandes.
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "50000"))

TABLE_NAME = "staging_acidentes_pessoa"


# --------------------------------------------------------------------------- #
# 2. LOGGING
# --------------------------------------------------------------------------- #

def configurar_logging() -> logging.Logger:
    logger = logging.getLogger("carga_staging_prf")
    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler("carga_staging_prf.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


logger = configurar_logging()


# --------------------------------------------------------------------------- #
# 3. DDL DA TABELA DE STAGING
# --------------------------------------------------------------------------- #

DDL_STAGING = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    -- Campos de Controle/Auditoria da Staging
    id_staging BIGSERIAL PRIMARY KEY,
    data_carga TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    fonte_registro VARCHAR(255) NOT NULL,

    -- Variáveis do Dicionário PRF (Dados do BAT)
    id BIGINT,
    pesid BIGINT,
    data_inversa DATE,
    dia_semana VARCHAR(20),
    horario TIME,
    uf VARCHAR(5),
    br VARCHAR(10),
    km NUMERIC(10, 2),
    municipio VARCHAR(150),
    causa_principal VARCHAR(10),
    causa_acidente TEXT,
    ordem_tipo_acidente INT,
    tipo_acidente TEXT,
    classificacao_acidente VARCHAR(50),
    fase_dia VARCHAR(30),
    sentido_via VARCHAR(30),
    condicao_metereologica VARCHAR(50),
    tipo_pista VARCHAR(30),
    tracado_via VARCHAR(100),
    uso_solo VARCHAR(10),
    id_veiculo BIGINT,
    tipo_veiculo VARCHAR(50),
    marca VARCHAR(100),
    ano_fabricacao_veiculo INT,
    tipo_envolvido VARCHAR(50),
    estado_fisico VARCHAR(50),
    idade INT,
    sexo VARCHAR(20),
    ilesos INT,
    feridos_leves INT,
    feridos_graves INT,
    mortos INT,
    latitude NUMERIC(12, 8),
    longitude NUMERIC(12, 8),
    regional VARCHAR(100),
    delegacia VARCHAR(100),
    uop VARCHAR(100)
);
"""

# Colunas esperadas na tabela final (na ordem do DDL, sem os campos de
# controle que são gerenciados à parte).
COLUNAS_STAGING = [
    "id", "pesid", "data_inversa", "dia_semana", "horario", "uf", "br", "km",
    "municipio", "causa_principal", "causa_acidente", "ordem_tipo_acidente",
    "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via",
    "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo",
    "id_veiculo", "tipo_veiculo", "marca", "ano_fabricacao_veiculo",
    "tipo_envolvido", "estado_fisico", "idade", "sexo", "ilesos",
    "feridos_leves", "feridos_graves", "mortos", "latitude", "longitude",
    "regional", "delegacia", "uop",
]

# Colunas que devem ser tratadas como inteiro (aceitam NULL -> Int64 do pandas)
COLUNAS_INTEIRAS = [
    "id", "pesid", "br", "ordem_tipo_acidente", "id_veiculo",
    "ano_fabricacao_veiculo", "idade", "ilesos", "feridos_leves",
    "feridos_graves", "mortos",
]

# Colunas numéricas decimais "comuns" (vírgula -> ponto, sem validação de faixa)
COLUNAS_DECIMAIS = []

# Colunas tratadas pela rotina de sanitização de coordenadas/medidas
# geográficas (ver `normalizar_coordenada`), cada uma com seu tipo de
# validação de faixa (limite de valor absoluto aceitável).
COLUNAS_COORDENADAS = {
    "latitude": "lat",     # limite: [-90, 90]
    "longitude": "lon",    # limite: [-180, 180]
    "km": "km",            # limite: [0, 9999] (extensão máxima plausível de uma BR)
}


# --------------------------------------------------------------------------- #
# 4. FUNÇÕES DE TRATAMENTO / TRANSFORMAÇÃO
# --------------------------------------------------------------------------- #

def normalizar_nome_coluna(nome: str) -> str:
    """
    Converte um nome de coluna para minúsculas, remove acentuação e
    substitui espaços/caracteres especiais por underscore.
    Ex.: 'classificação_acidente' -> 'classificacao_acidente'
         'data inversa' -> 'data_inversa'
    """
    nome = nome.strip().lower()
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
    nome = nome.replace(" ", "_").replace("-", "_")
    while "__" in nome:
        nome = nome.replace("__", "_")
    return nome.strip("_")


def padronizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={col: normalizar_nome_coluna(col) for col in df.columns})
    return df


def tratar_datas(serie: pd.Series) -> pd.Series:
    """Converte data no formato aaaa-mm-dd para date (YYYY-MM-DD). Inválidos -> NaT."""
    return pd.to_datetime(serie, format="%Y-%m-%d", errors="coerce").dt.date


def tratar_horario(serie: pd.Series) -> pd.Series:
    """Garante formato HH:MM:SS; valores inválidos viram NULL."""
    def _parse(v):
        if pd.isna(v) or str(v).strip() == "":
            return None
        v = str(v).strip()
        partes = v.split(":")
        if len(partes) == 2:
            v = f"{v}:00"
        try:
            time.strptime(v, "%H:%M:%S")
            return v
        except ValueError:
            return None

    return serie.apply(_parse)


def tratar_decimal(serie: pd.Series) -> pd.Series:
    """Substitui vírgula decimal por ponto e converte para float."""
    serie = serie.astype(str).str.strip().str.replace(",", ".", regex=False)
    serie = serie.replace({"": None, "nan": None, "None": None})
    return pd.to_numeric(serie, errors="coerce")


# --------------------------------------------------------------------------- #
# 4.1 SANITIZAÇÃO DE COORDENADAS GEOGRÁFICAS (latitude / longitude / km)
# --------------------------------------------------------------------------- #

# Limites de faixa válida por tipo de coordenada.
_LIMITES_COORDENADA = {
    "lat": 90.0,     # Latitude válida: [-90, 90]
    "lon": 180.0,    # Longitude válida: [-180, 180]
    "km": 9999.0,    # Km de rodovia: extensão máxima plausível de uma BR
}

# Quantidade máxima de divisões por 10 tentadas ao reescalar um valor
# "gigante" (ex.: -19843262 -> -19.843262 após 6 divisões).
_MAX_TENTATIVAS_ESCALA = 8


def normalizar_coordenada(valor, tipo_coordenada: str = "lat"):
    """
    Sanitiza um valor de coordenada geográfica (ou de quilometragem),
    tratando erros comuns dos arquivos CSV da PRF:

      1. Limpeza de string: remove espaços e troca vírgula decimal por ponto.
      2. Ajuste de escala: quando o valor absoluto excede o limite válido
         para o tipo de coordenada (ex.: latitude fora de [-90, 90]), o
         valor é sucessivamente dividido por 10 até entrar na faixa válida
         (ex.: -19843262 -> -19.843262, após 6 divisões).
      3. Validação estrita: se, mesmo após o ajuste de escala, o valor
         continuar fora da faixa válida, ou se o valor não puder ser
         convertido para número, o resultado é NULL.

    Parameters
    ----------
    valor : Any
        Valor bruto lido do CSV (string, float, NaN, etc.).
    tipo_coordenada : str
        Um de 'lat', 'lon' ou 'km' — define o limite de faixa válida usado
        na validação/ajuste de escala.

    Returns
    -------
    tuple[float | None, bool, bool]
        (valor_tratado, foi_ajustado, tornou_se_invalido)
        - valor_tratado: o número final (ou None se inválido/corrompido).
        - foi_ajustado: True se foi necessário reescalar o valor (dividir
          por potências de 10) para trazê-lo à faixa válida.
        - tornou_se_invalido: True se o valor original não estava vazio mas
          precisou ser convertido para NULL (não numérico ou fora de faixa
          mesmo após o ajuste de escala).
    """
    limite = _LIMITES_COORDENADA.get(tipo_coordenada, 90.0)

    # 1. Valores nulos/vazios permanecem nulos, sem contar como "inválidos".
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None, False, False

    texto = str(valor).strip()
    if texto == "" or texto.lower() in ("nan", "none", "na", "null"):
        return None, False, False

    # 1. Limpeza de string: vírgula -> ponto.
    texto = texto.replace(",", ".")

    # Converte para número; texto inválido/corrompido -> NULL.
    try:
        numero = float(texto)
    except ValueError:
        return None, False, True

    # 2. Ajuste de escala: divide por 10 sucessivamente até caber na faixa
    #    válida (ou até esgotar as tentativas, evitando loop infinito para
    #    valores absurdos ou iguais a zero).
    tentativas = 0
    while abs(numero) > limite and numero != 0 and tentativas < _MAX_TENTATIVAS_ESCALA:
        numero /= 10.0
        tentativas += 1

    # 3. Validação estrita: se ainda estiver fora da faixa, descarta.
    if abs(numero) > limite:
        return None, False, True

    foi_ajustado = tentativas > 0
    return numero, foi_ajustado, False


def tratar_coordenada_serie(serie: pd.Series, tipo_coordenada: str, nome_coluna: str) -> pd.Series:
    """
    Aplica `normalizar_coordenada` a uma coluna inteira do DataFrame e
    registra em log (WARNING) quantos valores foram ajustados de escala e
    quantos foram convertidos para NULL por estarem corrompidos ou fora dos
    limites geográficos válidos.
    """
    resultados = serie.apply(lambda v: normalizar_coordenada(v, tipo_coordenada))

    valores = resultados.apply(lambda t: t[0])
    qtd_ajustados = int(resultados.apply(lambda t: t[1]).sum())
    qtd_invalidos = int(resultados.apply(lambda t: t[2]).sum())

    if qtd_ajustados or qtd_invalidos:
        logger.warning(
            "Coluna '%s': %d valor(es) tiveram a escala decimal ajustada "
            "automaticamente e %d valor(es) foram convertidos para NULL "
            "por estarem corrompidos ou fora dos limites geográficos "
            "válidos (tipo='%s', limite=±%.1f).",
            nome_coluna, qtd_ajustados, qtd_invalidos, tipo_coordenada,
            _LIMITES_COORDENADA.get(tipo_coordenada, 90.0),
        )

    return pd.Series(valores.tolist(), index=serie.index, dtype="float64")


def tratar_inteiro(serie: pd.Series) -> pd.Series:
    """
    Converte para inteiro anulável (Int64). Strings vazias/ inválidas -> NULL.
    O valor sentinela '-1' do dicionário PRF (idade não informada, etc.) é
    preservado como está, conforme o padrão oficial da PRF.
    """
    serie = serie.astype(str).str.strip()
    serie = serie.replace({"": None, "nan": None, "None": None, "NA": None})
    return pd.to_numeric(serie, errors="coerce").astype("Int64")


def tratar_texto(serie: pd.Series) -> pd.Series:
    """Faz um trim simples em colunas de texto, preservando NULLs."""
    return serie.where(serie.isna(), serie.astype(str).str.strip())


def transformar_dataframe(df: pd.DataFrame, nome_arquivo: str) -> pd.DataFrame:
    """
    Aplica todas as regras de tratamento definidas no dicionário de variáveis
    PRF 2017 sobre o DataFrame lido (tudo como string) e devolve um
    DataFrame pronto para inserção na staging.
    """
    df = padronizar_colunas(df)

    # Garante que todas as colunas esperadas existam (preenche com NULL se
    # o CSV de origem não tiver alguma delas).
    for col in COLUNAS_STAGING:
        if col not in df.columns:
            df[col] = None

    # Mantém apenas as colunas relevantes, na ordem da staging.
    df = df[COLUNAS_STAGING].copy()

    # --- Datas ---
    if "data_inversa" in df.columns:
        df["data_inversa"] = tratar_datas(df["data_inversa"])

    # --- Horário ---
    if "horario" in df.columns:
        df["horario"] = tratar_horario(df["horario"])

    # --- Decimais "comuns" (vírgula -> ponto, sem validação de faixa) ---
    for col in COLUNAS_DECIMAIS:
        df[col] = tratar_decimal(df[col])

    # --- Coordenadas geográficas / quilometragem (latitude, longitude, km) ---
    # Sanitiza valores sem separador decimal (ex.: -19843262 -> -19.843262)
    # e descarta para NULL o que permanecer fora da faixa válida ou for
    # ilegível, evitando estouro de precisão do NUMERIC e erros de validação
    # geográfica durante a carga.
    for col, tipo_coord in COLUNAS_COORDENADAS.items():
        df[col] = tratar_coordenada_serie(df[col], tipo_coord, col)

    # --- Inteiros ---
    for col in COLUNAS_INTEIRAS:
        df[col] = tratar_inteiro(df[col])

    # --- Texto: trim simples nas demais colunas ---
    colunas_texto = [
        c for c in COLUNAS_STAGING
        if c not in COLUNAS_DECIMAIS + list(COLUNAS_COORDENADAS) + COLUNAS_INTEIRAS
        + ["data_inversa", "horario"]
    ]
    for col in colunas_texto:
        df[col] = tratar_texto(df[col])

    # --- Campo de controle: fonte do registro ---
    df["fonte_registro"] = nome_arquivo
    # data_carga é omitida propositalmente para que o PostgreSQL utilize
    # o DEFAULT CURRENT_TIMESTAMP definido no DDL.

    return df


# --------------------------------------------------------------------------- #
# 5. FUNÇÕES DE BANCO DE DADOS
# --------------------------------------------------------------------------- #

def criar_engine(config: DBConfig) -> Engine:
    return create_engine(config.sqlalchemy_url, pool_pre_ping=True)


def garantir_tabela_staging(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text(DDL_STAGING))
    logger.info("Tabela '%s' verificada/criada com sucesso.", TABLE_NAME)


def inserir_via_copy(engine: Engine, df: pd.DataFrame) -> int:
    """
    Insere o DataFrame na tabela de staging usando o comando COPY do
    PostgreSQL (via psycopg2 raw connection), que é ordens de magnitude
    mais rápido que INSERTs linha a linha ou to_sql tradicional.
    """
    if df.empty:
        return 0

    colunas = list(df.columns)
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False, sep="\t", na_rep="\\N")
    buffer.seek(0)

    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cursor:
            cols_sql = ", ".join(colunas)
            cursor.copy_expert(
                f"COPY {TABLE_NAME} ({cols_sql}) FROM STDIN WITH (FORMAT csv, "
                f"DELIMITER E'\\t', NULL '\\N')",
                buffer,
            )
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()

    return len(df)


# --------------------------------------------------------------------------- #
# 6. LEITURA DOS CSVs (COM SUPORTE A CHUNKS)
# --------------------------------------------------------------------------- #

def ler_csv_em_chunks(caminho: Path, chunksize: int = CHUNK_SIZE) -> Iterable[pd.DataFrame]:
    """
    Lê um CSV da PRF em lotes, testando encoding latin1 e, em caso de falha,
    utf-8. Sempre força dtype=str para evitar perda/erro de tipagem
    pelo pandas na leitura bruta.
    """
    encodings_para_tentar = ["latin1", "utf-8"]
    ultimo_erro: Exception | None = None

    for encoding in encodings_para_tentar:
        try:
            leitor = pd.read_csv(
                caminho,
                sep=";",
                encoding=encoding,
                dtype=str,
                chunksize=chunksize,
                low_memory=False,
                keep_default_na=True,
            )
            # Testa a leitura do primeiro chunk para validar o encoding antes
            # de devolver o gerador (evita falhar no meio do processamento).
            primeiro_chunk = next(leitor)
            yield primeiro_chunk
            for chunk in leitor:
                yield chunk
            return
        except (UnicodeDecodeError, StopIteration) as erro:
            ultimo_erro = erro
            continue

    if ultimo_erro:
        raise ValueError(
            f"Não foi possível ler o arquivo '{caminho.name}' com os "
            f"encodings testados {encodings_para_tentar}: {ultimo_erro}"
        )


# --------------------------------------------------------------------------- #
# 7. PROCESSAMENTO DE UM ARQUIVO
# --------------------------------------------------------------------------- #

def processar_arquivo(engine: Engine, caminho: Path) -> tuple[int, int]:
    """
    Processa um único arquivo CSV: lê em lotes, transforma e insere na
    staging. Retorna (linhas_lidas, linhas_inseridas).
    """
    logger.info("Iniciando processamento do arquivo: %s", caminho.name)
    inicio = time.perf_counter()

    total_lidas = 0
    total_inseridas = 0

    try:
        for numero_lote, chunk in enumerate(ler_csv_em_chunks(caminho), start=1):
            total_lidas += len(chunk)
            df_tratado = transformar_dataframe(chunk, caminho.name)
            inseridas = inserir_via_copy(engine, df_tratado)
            total_inseridas += inseridas
            logger.info(
                "  Lote %d: %d linhas lidas | %d linhas inseridas (arquivo: %s)",
                numero_lote, len(chunk), inseridas, caminho.name,
            )
    except Exception:
        logger.exception("Falha ao processar o arquivo '%s'.", caminho.name)
        raise
    finally:
        duracao = time.perf_counter() - inicio
        logger.info(
            "Arquivo '%s' finalizado em %.2fs | Total lido: %d | Total inserido: %d",
            caminho.name, duracao, total_lidas, total_inseridas,
        )

    return total_lidas, total_inseridas


# --------------------------------------------------------------------------- #
# 8. ORQUESTRAÇÃO PRINCIPAL
# --------------------------------------------------------------------------- #

def executar_carga(diretorio_csv: str, config: DBConfig | None = None) -> None:
    config = config or DBConfig()
    pasta = Path(diretorio_csv)

    if not pasta.is_dir():
        logger.error("Diretório de CSVs não encontrado: %s", pasta.resolve())
        sys.exit(1)

    arquivos_csv = sorted(pasta.glob("*.csv"))
    if not arquivos_csv:
        logger.warning("Nenhum arquivo .csv encontrado em: %s", pasta.resolve())
        return

    logger.info("Encontrados %d arquivo(s) CSV em '%s'.", len(arquivos_csv), pasta)

    engine = criar_engine(config)
    garantir_tabela_staging(engine)

    resumo_geral = {"lidas": 0, "inseridas": 0, "arquivos_com_erro": []}
    inicio_total = time.perf_counter()

    for arquivo in arquivos_csv:
        try:
            lidas, inseridas = processar_arquivo(engine, arquivo)
            resumo_geral["lidas"] += lidas
            resumo_geral["inseridas"] += inseridas
        except Exception as erro:
            resumo_geral["arquivos_com_erro"].append((arquivo.name, str(erro)))
            logger.error("Arquivo '%s' pulado devido a erro: %s", arquivo.name, erro)
            continue

    duracao_total = time.perf_counter() - inicio_total

    logger.info("=" * 70)
    logger.info("RESUMO DA CARGA")
    logger.info("Arquivos processados com sucesso: %d",
                len(arquivos_csv) - len(resumo_geral["arquivos_com_erro"]))
    logger.info("Arquivos com erro: %d", len(resumo_geral["arquivos_com_erro"]))
    for nome, erro in resumo_geral["arquivos_com_erro"]:
        logger.info("   - %s: %s", nome, erro)
    logger.info("Total de linhas lidas: %d", resumo_geral["lidas"])
    logger.info("Total de linhas inseridas: %d", resumo_geral["inseridas"])
    logger.info("Tempo total decorrido: %.2fs", duracao_total)
    logger.info("=" * 70)


# --------------------------------------------------------------------------- #
# 9. PONTO DE ENTRADA (CLI)
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Carga de arquivos CSV de acidentes da PRF (dados por pessoa, "
            "dicionário 2017) para tabela de staging PostgreSQL."
        )
    )
    parser.add_argument(
        "--csv-dir",
        dest="csv_dir",
        default=DEFAULT_CSV_DIR,
        help="Diretório contendo os arquivos .csv da PRF (default: %(default)s)",
    )
    args = parser.parse_args()

    executar_carga(args.csv_dir)
