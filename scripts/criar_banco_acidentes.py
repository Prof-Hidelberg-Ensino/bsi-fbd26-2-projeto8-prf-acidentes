#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
criar_banco_acidentes.py
========================
Cria o schema `acidentes_brasil` (conforme dicionario_de_dados_v3 / DER_PRF_V2)
e o POPULA a partir da tabela de staging `staging_acidentes_pessoa`
(uma linha por pessoa x causa x tipo de acidente).

Tabelas criadas:
  UF, RODOVIA, LOCAL_OCORRENCIA, ACIDENTE, TIPO_ACIDENTE, CAUSA,
  ACIDENTE_Tem_Tipo, ACIDENTE_Tem_Causa, VEICULO, PESSOA

A tabela de staging NAO e alterada (somente SELECT).

Modos
-----
  --modo relatorio   (padrao) executa TUDO dentro de uma transacao, imprime o
                     que seria carregado e da ROLLBACK. Nada fica gravado.
  --modo executar    mesma carga, mas com COMMIT.

Exemplos
--------
  export DB_URL="postgresql+psycopg2://usuario:senha@localhost:5432/prf"
  python criar_banco_acidentes.py --modo relatorio
  python criar_banco_acidentes.py --modo executar --recriar
  python criar_banco_acidentes.py --modo executar --recriar --snv rodovias_Geo.json
  python criar_banco_acidentes.py --so-ddl schema_acidentes_brasil.sql   # nao conecta no banco
"""
import argparse
import csv
import json
import os
import re
import sys
import time

# --------------------------------------------------------------------------- #
# Dados estaticos
# --------------------------------------------------------------------------- #
UFS = [
    ("AC", "Acre", "Norte"), ("AL", "Alagoas", "Nordeste"), ("AM", "Amazonas", "Norte"),
    ("AP", "Amapá", "Norte"), ("BA", "Bahia", "Nordeste"), ("CE", "Ceará", "Nordeste"),
    ("DF", "Distrito Federal", "Centro-Oeste"), ("ES", "Espírito Santo", "Sudeste"),
    ("GO", "Goiás", "Centro-Oeste"), ("MA", "Maranhão", "Nordeste"),
    ("MG", "Minas Gerais", "Sudeste"), ("MS", "Mato Grosso do Sul", "Centro-Oeste"),
    ("MT", "Mato Grosso", "Centro-Oeste"), ("PA", "Pará", "Norte"),
    ("PB", "Paraíba", "Nordeste"), ("PE", "Pernambuco", "Nordeste"),
    ("PI", "Piauí", "Nordeste"), ("PR", "Paraná", "Sul"),
    ("RJ", "Rio de Janeiro", "Sudeste"), ("RN", "Rio Grande do Norte", "Nordeste"),
    ("RO", "Rondônia", "Norte"), ("RR", "Roraima", "Norte"),
    ("RS", "Rio Grande do Sul", "Sul"), ("SC", "Santa Catarina", "Sul"),
    ("SE", "Sergipe", "Nordeste"), ("SP", "São Paulo", "Sudeste"),
    ("TO", "Tocantins", "Norte"),
]

# colunas que a staging precisa ter (nomes do CSV de amostra)
COLS_OBRIGATORIAS = [
    "id", "pesid", "data_inversa", "horario", "uf", "br", "km", "municipio",
    "causa_principal", "causa_acidente", "ordem_tipo_acidente", "tipo_acidente",
    "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica",
    "tipo_pista", "tracado_via", "uso_solo", "id_veiculo", "tipo_veiculo", "marca",
    "ano_fabricacao_veiculo", "tipo_envolvido", "estado_fisico", "idade", "sexo",
    "latitude", "longitude",
]
# Colunas da staging que NAO existem no modelo (ficam so na staging):
#   id_staging, data_carga, fonte_registro, dia_semana, ilesos, feridos_leves,
#   feridos_graves, mortos, regional, delegacia, uop, latitude_unidade, longitude_unidade

# --------------------------------------------------------------------------- #
# DDL
# --------------------------------------------------------------------------- #
DDL = """
CREATE SCHEMA {S};

CREATE TYPE {S}.gravidade_acidente AS ENUM
    ('Sem Vítimas', 'Com Vítimas Feridas', 'Com Vítimas Fatais', 'Ignorado');
CREATE TYPE {S}.papel_pessoa AS ENUM ('Condutor', 'Passageiro', 'Pedestre');
CREATE TYPE {S}.sexo_pessoa  AS ENUM ('Masculino', 'Feminino', 'Inválido', 'Não Informado');

CREATE TABLE {S}.uf (
    sigla  CHAR(2)     PRIMARY KEY,
    nome   VARCHAR(30) NOT NULL UNIQUE,
    regiao VARCHAR(12) NOT NULL
           CHECK (regiao IN ('Norte', 'Nordeste', 'Centro-Oeste', 'Sudeste', 'Sul'))
);

CREATE TABLE {S}.rodovia (
    id_rodovia BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    uf         CHAR(2) NOT NULL REFERENCES {S}.uf (sigla),
    br         INT     NOT NULL CHECK (br > 0),
    km_inicial NUMERIC(6,1) CHECK (km_inicial >= 0),
    km_final   NUMERIC(6,1) CHECK (km_final >= 0),
    CONSTRAINT uq_rodovia_uf_br UNIQUE (uf, br),
    CONSTRAINT ck_rodovia_km CHECK (km_final IS NULL OR km_inicial IS NULL OR km_final >= km_inicial)
);

CREATE TABLE {S}.local_ocorrencia (
    id_local   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_rodovia BIGINT NOT NULL REFERENCES {S}.rodovia (id_rodovia),
    km         NUMERIC(6,1) CHECK (km >= 0),
    municipio  VARCHAR(100)
);
{UQ_LOCAL}
CREATE TABLE {S}.acidente (
    id_acidente            BIGINT PRIMARY KEY,
    id_local               BIGINT NOT NULL REFERENCES {S}.local_ocorrencia (id_local),
    classificacao_gravidade {S}.gravidade_acidente NOT NULL,
    condicao_meteorologica VARCHAR(50)
                           CHECK (condicao_meteorologica IS NULL OR btrim(condicao_meteorologica) <> ''),
    data_ocorrencia        DATE NOT NULL,
    fase_dia               VARCHAR(30) NOT NULL CHECK (btrim(fase_dia) <> ''),
    horario                TIME NOT NULL,
    latitude               NUMERIC(10,8) CHECK (latitude  BETWEEN -90  AND 90),
    longitude              NUMERIC(11,8) CHECK (longitude BETWEEN -180 AND 180),
    sentido_via            VARCHAR(20) NOT NULL CHECK (btrim(sentido_via) <> ''),
    tipo_pista             VARCHAR(30) CHECK (tipo_pista IS NULL OR btrim(tipo_pista) <> ''),
    tracado_via            VARCHAR(50) CHECK (tracado_via IS NULL OR btrim(tracado_via) <> ''),
    uso_solo_urbano        BOOLEAN
);

CREATE TABLE {S}.tipo_acidente (
    id_tipo   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    descricao VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE {S}.causa (
    id_causa  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    descricao VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE {S}.acidente_tem_tipo (
    id_tem_tipo BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente BIGINT NOT NULL REFERENCES {S}.acidente (id_acidente),
    id_tipo     BIGINT NOT NULL REFERENCES {S}.tipo_acidente (id_tipo),
    ordem       INT    NOT NULL CHECK (ordem >= 1),
    CONSTRAINT uq_tem_tipo_tipo  UNIQUE (id_acidente, id_tipo),
    CONSTRAINT uq_tem_tipo_ordem UNIQUE (id_acidente, ordem)
);

CREATE TABLE {S}.acidente_tem_causa (
    id_tem_causa    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente     BIGINT  NOT NULL REFERENCES {S}.acidente (id_acidente),
    id_causa        BIGINT  NOT NULL REFERENCES {S}.causa (id_causa),
    causa_principal BOOLEAN NOT NULL,
    CONSTRAINT uq_tem_causa UNIQUE (id_acidente, id_causa)
);
CREATE UNIQUE INDEX uq_tem_causa_principal
    ON {S}.acidente_tem_causa (id_acidente) WHERE causa_principal;

CREATE TABLE {S}.veiculo (
    id_veiculo     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente    BIGINT NOT NULL REFERENCES {S}.acidente (id_acidente),
    codigo_veiculo BIGINT UNIQUE,
    ano_fabricacao INT CHECK (ano_fabricacao >= 1900),
    marca          VARCHAR(50),
    tipo_veiculo   VARCHAR(50)
);

CREATE TABLE {S}.pessoa (
    id_envolvido      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente       BIGINT NOT NULL REFERENCES {S}.acidente (id_acidente),
    id_veiculo        BIGINT REFERENCES {S}.veiculo (id_veiculo),
    id_pessoa         BIGINT UNIQUE,
    estado_fisico     VARCHAR(30),
    idade             INT CHECK (idade = -1 OR idade BETWEEN 0 AND 120),
    papel_no_acidente {S}.papel_pessoa,
    sexo              {S}.sexo_pessoa
);

-- indices nas chaves estrangeiras (o PostgreSQL nao cria automaticamente)
CREATE INDEX ix_acidente_local       ON {S}.acidente (id_local);
CREATE INDEX ix_acidente_data        ON {S}.acidente (data_ocorrencia);
CREATE INDEX ix_tem_tipo_tipo        ON {S}.acidente_tem_tipo (id_tipo);
CREATE INDEX ix_tem_causa_causa      ON {S}.acidente_tem_causa (id_causa);
CREATE INDEX ix_veiculo_acidente     ON {S}.veiculo (id_acidente);
CREATE INDEX ix_pessoa_acidente      ON {S}.pessoa (id_acidente);
CREATE INDEX ix_pessoa_veiculo       ON {S}.pessoa (id_veiculo);
"""

UQ_LOCAL_PG15 = """
ALTER TABLE {S}.local_ocorrencia
    ADD CONSTRAINT uq_local UNIQUE NULLS NOT DISTINCT (id_rodovia, km, municipio);
"""
UQ_LOCAL_COMPAT = """
CREATE UNIQUE INDEX uq_local ON {S}.local_ocorrencia
    (id_rodovia, COALESCE(km, -1), COALESCE(municipio, ''));
"""


def ddl_text(schema, pg15=True):
    uq = UQ_LOCAL_PG15 if pg15 else UQ_LOCAL_COMPAT
    return DDL.replace("{UQ_LOCAL}", uq).replace("{S}", schema)


# --------------------------------------------------------------------------- #
# Expressoes de limpeza da staging (tolera colunas text/numeric/date e 'NULL')
# --------------------------------------------------------------------------- #
def T(c):   # texto limpo ('' e 'NULL' viram NULL)
    return f"NULLIF(NULLIF(btrim({c}::text), ''), 'NULL')"


def N(c):   # numerico seguro (aceita virgula decimal)
    t = T(c)
    return (f"CASE WHEN {t} ~ '^-?[0-9]+([.,][0-9]+)?$' "
            f"THEN replace({t}, ',', '.')::numeric END")


def I(c):   # inteiro seguro
    t = T(c)
    return f"CASE WHEN {t} ~ '^-?[0-9]+([.,]0+)?$' THEN split_part(replace({t}, ',', '.'), '.', 1)::bigint END"


def fix_coord(v, lim):
    """Conserta coordenada sem ponto decimal (ex.: -82930625 -> -8.2930625);
    o que continuar fora de [-lim, lim] vira NULL."""
    return (f"CASE WHEN {v} IS NULL THEN NULL "
            f"WHEN abs({v}) <= {lim} THEN {v} "
            f"WHEN abs({v}) / power(10, ceil(log(abs({v}) / {lim}.0))) <= {lim} "
            f"THEN {v} / power(10, ceil(log(abs({v}) / {lim}.0))) END")


# --------------------------------------------------------------------------- #
# Carga
# --------------------------------------------------------------------------- #
def run(conn, sql, label=None, show=True):
    t0 = time.time()
    res = conn.exec_driver_sql(sql)
    n = res.rowcount
    if show and label:
        print(f"  {label:<44} {n if n is not None and n >= 0 else '-':>10}  ({time.time() - t0:.1f}s)")
    return n


def scalar(conn, sql):
    return conn.exec_driver_sql(sql).scalar()


def carregar(conn, a, schema, report_rows):
    stg = f'"{a.schema_origem}"."{a.staging}"'

    # ---- preflight na staging -------------------------------------------- #
    cols = {r[0] for r in conn.exec_driver_sql(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = %(s)s AND table_name = %(t)s",
        {"s": a.schema_origem, "t": a.staging}).fetchall()}
    if not cols:
        sys.exit(f"ERRO: tabela {a.schema_origem}.{a.staging} nao encontrada.")
    faltam = [c for c in COLS_OBRIGATORIAS if c not in cols]
    if faltam:
        sys.exit(f"ERRO: colunas ausentes na staging: {faltam}")
    ordcol = "id_staging" if "id_staging" in cols else "ctid"
    total_stg = scalar(conn, f"SELECT count(*) FROM {stg}")
    print(f"\nStaging: {total_stg:,} linhas (ordem de desempate: {ordcol})")

    # ---- 1. staging limpa -------------------------------------------------- #
    print("\n[1] Lendo e limpando a staging")
    run(conn, f"""
        CREATE TEMP TABLE stg ON COMMIT DROP AS
        SELECT row_number() OVER (ORDER BY {ordcol}) AS ord,
               {I('id')}                      AS id,
               {I('pesid')}                   AS pesid,
               CASE WHEN {T('data_inversa')} ~ '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}'
                    THEN substr({T('data_inversa')}, 1, 10)::date END AS data_oc,
               CASE WHEN {T('horario')} ~ '^[0-9]{{1,2}}:[0-9]{{2}}(:[0-9]{{2}})?$'
                    THEN {T('horario')}::time END AS horario,
               upper({T('uf')})               AS uf,
               {I('br')}                      AS br,
               {N('km')}                      AS km_raw,
               {T('municipio')}               AS municipio,
               lower({T('causa_principal')})  AS causa_principal,
               {T('causa_acidente')}          AS causa,
               {I('ordem_tipo_acidente')}     AS ordem_tipo,
               {T('tipo_acidente')}           AS tipo,
               {T('classificacao_acidente')}  AS classificacao,
               {T('fase_dia')}                AS fase_dia,
               {T('sentido_via')}             AS sentido_via,
               {T('condicao_metereologica')}  AS condicao,
               {T('tipo_pista')}              AS tipo_pista,
               {T('tracado_via')}             AS tracado_via,
               lower({T('uso_solo')})         AS uso_solo,
               {I('id_veiculo')}              AS id_veic,
               {T('tipo_veiculo')}            AS tipo_veiculo,
               {T('marca')}                   AS marca,
               {I('ano_fabricacao_veiculo')}  AS ano_fab,
               {T('tipo_envolvido')}          AS tipo_env,
               {T('estado_fisico')}           AS estado_fisico,
               {I('idade')}                   AS idade,
               {T('sexo')}                    AS sexo,
               {N('latitude')}                AS lat_raw,
               {N('longitude')}               AS lon_raw
        FROM {stg}
    """, "linhas lidas")
    run(conn, "CREATE INDEX ON stg (id)", show=False)
    run(conn, "ANALYZE stg", show=False)
    sem_id = scalar(conn, "SELECT count(*) FROM stg WHERE id IS NULL")
    report_rows.append(("linhas da staging sem id (ignoradas)", sem_id))

    # ---- 2. nivel acidente + rejeicoes ----------------------------------- #
    print("\n[2] Consolidando acidentes (1 linha por id) e validando")
    ufs_sql = ",".join(f"'{u[0]}'" for u in UFS)
    run(conn, f"""
        CREATE TEMP TABLE acc ON COMMIT DROP AS
        SELECT DISTINCT ON (id)
               id, uf, br, data_oc, horario,
               CASE WHEN km_raw >= 0 AND km_raw < 100000 THEN round(km_raw, 1) END AS km,
               left(municipio, 100) AS municipio,
               CASE WHEN classificacao IN ('Sem Vítimas','Com Vítimas Feridas','Com Vítimas Fatais','Ignorado')
                    THEN classificacao ELSE 'Ignorado' END AS gravidade,
               left(condicao, 50)    AS condicao,
               left(fase_dia, 30)    AS fase_dia,
               left(sentido_via, 20) AS sentido_via,
               left(tipo_pista, 30)  AS tipo_pista,
               left(tracado_via, 50) AS tracado_via,
               CASE WHEN uso_solo IN ('sim','s','1','true') THEN true
                    WHEN uso_solo IN ('não','nao','n','0','false') THEN false END AS urbano,
               lat_raw, lon_raw,
               round({fix_coord('lat_raw', 90)}, 8)::numeric(10,8)  AS lat,
               round({fix_coord('lon_raw', 180)}, 8)::numeric(11,8) AS lon
        FROM stg WHERE id IS NOT NULL
        ORDER BY id, ord
    """, "acidentes distintos")
    run(conn, "CREATE UNIQUE INDEX ON acc (id)", show=False)
    # coordenada (0,0) nao e um ponto valido no Brasil
    run(conn, "UPDATE acc SET lat = NULL, lon = NULL WHERE lat = 0 AND lon = 0",
        "coordenadas (0,0) anuladas")

    run(conn, f"""
        CREATE TEMP TABLE rej ON COMMIT DROP AS
        SELECT id, uf, br, km, municipio,
               CASE WHEN uf IS NULL OR uf NOT IN ({ufs_sql}) THEN 'uf ausente/invalida'
                    WHEN br IS NULL OR br <= 0 THEN 'br ausente/invalido'
                    WHEN data_oc IS NULL THEN 'data ausente/invalida'
                    WHEN horario IS NULL THEN 'horario ausente/invalido'
                    WHEN fase_dia IS NULL THEN 'fase_dia ausente'
                    WHEN sentido_via IS NULL THEN 'sentido_via ausente'
               END AS motivo
        FROM acc
    """, show=False)
    run(conn, "DELETE FROM rej WHERE motivo IS NULL", show=False)
    run(conn, "CREATE UNIQUE INDEX ON rej (id)", show=False)
    run(conn, "CREATE TEMP TABLE acc_ok ON COMMIT DROP AS "
              "SELECT a.* FROM acc a WHERE NOT EXISTS (SELECT 1 FROM rej r WHERE r.id = a.id)",
        "acidentes validos")
    run(conn, "CREATE UNIQUE INDEX ON acc_ok (id)", show=False)
    # linhas da staging que pertencem a acidentes validos
    run(conn, "CREATE TEMP TABLE s_ok ON COMMIT DROP AS "
              "SELECT s.* FROM stg s JOIN acc_ok a ON a.id = s.id", "linhas da staging usadas")
    run(conn, "CREATE INDEX ON s_ok (id)", show=False)

    # ---- 3. dimensoes ------------------------------------------------------ #
    print("\n[3] Dimensoes")
    run(conn, f"INSERT INTO {schema}.uf (sigla, nome, regiao) VALUES "
              + ",".join("('%s','%s','%s')" % u for u in UFS), "UF")
    run(conn, f"""
        INSERT INTO {schema}.rodovia (uf, br)
        SELECT DISTINCT uf, br FROM acc_ok ORDER BY uf, br""", "RODOVIA")
    run(conn, f"""
        INSERT INTO {schema}.local_ocorrencia (id_rodovia, km, municipio)
        SELECT DISTINCT r.id_rodovia, a.km, a.municipio
        FROM acc_ok a JOIN {schema}.rodovia r ON r.uf = a.uf AND r.br = a.br""", "LOCAL_OCORRENCIA")
    run(conn, f"""
        INSERT INTO {schema}.tipo_acidente (descricao)
        SELECT DISTINCT left(tipo, 150) FROM s_ok WHERE tipo IS NOT NULL ORDER BY 1""", "TIPO_ACIDENTE")
    run(conn, f"""
        INSERT INTO {schema}.causa (descricao)
        SELECT DISTINCT left(causa, 150) FROM s_ok WHERE causa IS NOT NULL ORDER BY 1""", "CAUSA")

    # ---- 4. acidente -------------------------------------------------------- #
    print("\n[4] Acidentes")
    run(conn, f"""
        INSERT INTO {schema}.acidente
            (id_acidente, id_local, classificacao_gravidade, condicao_meteorologica,
             data_ocorrencia, fase_dia, horario, latitude, longitude, sentido_via,
             tipo_pista, tracado_via, uso_solo_urbano)
        SELECT a.id, l.id_local, a.gravidade::{schema}.gravidade_acidente, a.condicao,
               a.data_oc, a.fase_dia, a.horario, a.lat, a.lon, a.sentido_via,
               a.tipo_pista, a.tracado_via, a.urbano
        FROM acc_ok a
        JOIN {schema}.rodovia r ON r.uf = a.uf AND r.br = a.br
        JOIN {schema}.local_ocorrencia l
          ON l.id_rodovia = r.id_rodovia
         AND l.km        IS NOT DISTINCT FROM a.km
         AND l.municipio IS NOT DISTINCT FROM a.municipio
        ORDER BY a.id""", "ACIDENTE")

    # ---- 5. N:N ------------------------------------------------------------- #
    print("\n[5] Tipos e causas por acidente")
    run(conn, f"""
        INSERT INTO {schema}.acidente_tem_tipo (id_acidente, id_tipo, ordem)
        SELECT id, id_tipo,
               row_number() OVER (PARTITION BY id ORDER BY o NULLS LAST, id_tipo)
        FROM (SELECT s.id, t.id_tipo, min(s.ordem_tipo) AS o
              FROM s_ok s JOIN {schema}.tipo_acidente t ON t.descricao = left(s.tipo, 150)
              GROUP BY s.id, t.id_tipo) x
        ORDER BY id, 3""", "ACIDENTE_Tem_Tipo")
    run(conn, f"""
        INSERT INTO {schema}.acidente_tem_causa (id_acidente, id_causa, causa_principal)
        SELECT id, id_causa,
               princ AND row_number() OVER (PARTITION BY id, princ ORDER BY primeira) = 1
        FROM (SELECT s.id, c.id_causa,
                     bool_or(s.causa_principal IN ('sim','s','1','true')) AS princ,
                     min(s.ord) AS primeira
              FROM s_ok s JOIN {schema}.causa c ON c.descricao = left(s.causa, 150)
              GROUP BY s.id, c.id_causa) x
        ORDER BY id, primeira""", "ACIDENTE_Tem_Causa")

    # ---- 6. veiculo --------------------------------------------------------- #
    print("\n[6] Veiculos e pessoas")
    run(conn, """
        CREATE TEMP TABLE veic ON COMMIT DROP AS
        SELECT row_number() OVER (ORDER BY id, ord) AS id_veiculo,
               id AS id_acidente, id_veic AS codigo_orig,
               CASE WHEN row_number() OVER (PARTITION BY id_veic ORDER BY id, ord) = 1
                    THEN id_veic END AS codigo_veiculo,
               CASE WHEN ano_fab BETWEEN 1900 AND 2100 THEN ano_fab::int END AS ano_fab,
               left(marca, 50) AS marca, left(tipo_veiculo, 50) AS tipo_veiculo
        FROM (SELECT DISTINCT ON (id, id_veic) *
              FROM s_ok WHERE id_veic IS NOT NULL
              ORDER BY id, id_veic, ord) x""", "veiculos distintos (id, id_veiculo)")
    run(conn, "CREATE INDEX ON veic (id_acidente, codigo_orig)", show=False)
    run(conn, f"""
        INSERT INTO {schema}.veiculo
            (id_veiculo, id_acidente, codigo_veiculo, ano_fabricacao, marca, tipo_veiculo)
        OVERRIDING SYSTEM VALUE
        SELECT id_veiculo, id_acidente, codigo_veiculo, ano_fab, marca, tipo_veiculo
        FROM veic ORDER BY id_veiculo""", "VEICULO")
    conn.exec_driver_sql(
        f"SELECT setval(pg_get_serial_sequence('{schema}.veiculo', 'id_veiculo'), "
        f"COALESCE(max(id_veiculo), 1), max(id_veiculo) IS NOT NULL) FROM {schema}.veiculo")

    run(conn, f"""
        INSERT INTO {schema}.pessoa
            (id_acidente, id_veiculo, id_pessoa, estado_fisico, idade, papel_no_acidente, sexo)
        SELECT p.id, v.id_veiculo,
               CASE WHEN row_number() OVER (PARTITION BY p.pesid ORDER BY p.id, p.ord) = 1
                    THEN p.pesid END,
               left(p.estado_fisico, 30),
               CASE WHEN p.idade = -1 OR p.idade BETWEEN 0 AND 120 THEN p.idade::int END,
               CASE lower(p.tipo_env)
                    WHEN 'condutor'   THEN 'Condutor'
                    WHEN 'passageiro' THEN 'Passageiro'
                    WHEN 'pedestre'   THEN 'Pedestre' END::{schema}.papel_pessoa,
               CASE lower(p.sexo)
                    WHEN 'masculino'     THEN 'Masculino'
                    WHEN 'feminino'      THEN 'Feminino'
                    WHEN 'inválido'      THEN 'Inválido'
                    WHEN 'invalido'      THEN 'Inválido'
                    WHEN 'não informado' THEN 'Não Informado'
                    WHEN 'nao informado' THEN 'Não Informado'
                    WHEN 'ignorado'      THEN 'Não Informado' END::{schema}.sexo_pessoa
        FROM (SELECT DISTINCT ON (id, pesid) *
              FROM s_ok WHERE pesid IS NOT NULL ORDER BY id, pesid, ord) p
        LEFT JOIN veic v ON v.id_acidente = p.id AND v.codigo_orig = p.id_veic
        ORDER BY p.id, p.ord""", "PESSOA")

    # ---- 7. SNV opcional ---------------------------------------------------- #
    if a.snv:
        print("\n[7] km_inicial / km_final a partir do SNV")
        ext = ler_snv(a.snv)
        if ext:
            conn.exec_driver_sql("CREATE TEMP TABLE snv_ext (uf CHAR(2), br INT, kmi NUMERIC, kmf NUMERIC) ON COMMIT DROP")
            conn.exec_driver_sql("INSERT INTO snv_ext VALUES (%s, %s, %s, %s)", ext)
            run(conn, f"""
                UPDATE {schema}.rodovia r
                   SET km_inicial = round(e.kmi, 1), km_final = round(e.kmf, 1)
                  FROM snv_ext e
                 WHERE e.uf = r.uf AND e.br = r.br AND e.kmi >= 0 AND e.kmf >= e.kmi
                   AND e.kmf < 100000""", "RODOVIA com extensao do SNV")
        else:
            print("  (nenhum trecho utilizavel no arquivo)")

    # ---- 8. estatisticas para o relatorio ---------------------------------- #
    q = lambda s: scalar(conn, s)
    report_rows += [
        ("acidentes distintos na staging", q("SELECT count(*) FROM acc")),
        ("acidentes carregados", q(f"SELECT count(*) FROM {schema}.acidente")),
        ("acidentes REJEITADOS", q("SELECT count(*) FROM rej")),
        ("coordenadas consertadas (escala decimal)",
         q("SELECT count(*) FROM acc_ok WHERE lat IS NOT NULL AND lat_raw IS NOT NULL AND lat <> lat_raw")
         + q("SELECT count(*) FROM acc_ok WHERE lon IS NOT NULL AND lon_raw IS NOT NULL AND lon <> lon_raw")),
        ("coordenadas anuladas (irrecuperaveis)",
         q("SELECT count(*) FROM acc_ok WHERE (lat IS NULL AND lat_raw IS NOT NULL) "
           "OR (lon IS NULL AND lon_raw IS NOT NULL)")),
        ("acidentes sem coordenada", q(f"SELECT count(*) FROM {schema}.acidente WHERE latitude IS NULL OR longitude IS NULL")),
        ("kms invalidos anulados",
         q("SELECT count(*) FROM acc_ok a JOIN (SELECT DISTINCT ON (id) id, km_raw FROM stg WHERE id IS NOT NULL ORDER BY id, ord) s "
           "ON s.id = a.id WHERE s.km_raw IS NOT NULL AND a.km IS NULL")),
        ("pessoas: papel 'Testemunha'/outro -> NULL",
         q(f"SELECT count(*) FROM {schema}.pessoa WHERE papel_no_acidente IS NULL")),
        ("pessoas: idade fora de 0-120 -> NULL",
         q("SELECT count(*) FROM (SELECT DISTINCT ON (id, pesid) idade FROM s_ok WHERE pesid IS NOT NULL ORDER BY id, pesid, ord) x "
           "WHERE idade IS NOT NULL AND NOT (idade = -1 OR idade BETWEEN 0 AND 120)")),
        ("veiculos: ano de fabricacao invalido -> NULL",
         q("SELECT count(*) FROM (SELECT DISTINCT ON (id, id_veic) ano_fab FROM s_ok WHERE id_veic IS NOT NULL ORDER BY id, id_veic, ord) x "
           "WHERE ano_fab IS NOT NULL AND NOT ano_fab BETWEEN 1900 AND 2100")),
        ("linhas da staging com pesid nulo (sem pessoa)",
         q("SELECT count(*) FROM s_ok WHERE pesid IS NULL")),
        ("acidentes sem causa principal", q(
            f"SELECT count(*) FROM {schema}.acidente a WHERE NOT EXISTS "
            f"(SELECT 1 FROM {schema}.acidente_tem_causa c WHERE c.id_acidente = a.id_acidente AND c.causa_principal)")),
    ]
    rej_motivos = conn.exec_driver_sql(
        "SELECT motivo, count(*) FROM rej GROUP BY 1 ORDER BY 2 DESC").fetchall()
    rej_rows = conn.exec_driver_sql(
        "SELECT id, motivo, uf, br, km, municipio FROM rej ORDER BY id").fetchall()
    return rej_motivos, rej_rows


def ler_snv(path):
    """Agrega km minimo/maximo por (UF, BR) do GeoJSON do SNV (DNIT)."""
    with open(path, encoding="utf-8") as f:
        gj = json.load(f)
    feats = gj["features"] if isinstance(gj, dict) and "features" in gj else gj
    agg = {}
    for ft in feats:
        p = ft.get("properties", ft)
        uf = (p.get("Unidade_Federacao") or p.get("uf") or "").strip().upper()
        try:
            br = int(str(p.get("Codigo_BR") or p.get("br")).strip())
            k1 = float(p.get("Quilometragem_Inicio"))
            k2 = float(p.get("Quilometragem_Fim"))
        except (TypeError, ValueError):
            continue
        if len(uf) != 2:
            continue
        lo, hi = min(k1, k2), max(k1, k2)
        cur = agg.get((uf, br))
        agg[(uf, br)] = (lo, hi) if cur is None else (min(cur[0], lo), max(cur[1], hi))
    return [(uf, br, lo, hi) for (uf, br), (lo, hi) in agg.items()]


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Cria e popula o schema acidentes_brasil a partir da staging.")
    ap.add_argument("--db-url", default=os.environ.get("DB_URL"),
                    help="URL SQLAlchemy (ou variavel DB_URL). Ex.: postgresql+psycopg2://user:senha@localhost:5432/prf")
    ap.add_argument("--staging", default="staging_acidentes_pessoa")
    ap.add_argument("--schema-origem", default="public", help="schema da tabela de staging")
    ap.add_argument("--schema", default="acidentes_brasil", help="schema de destino")
    ap.add_argument("--modo", choices=["relatorio", "executar"], default="relatorio")
    ap.add_argument("--recriar", action="store_true",
                    help="apaga o schema de destino (DROP SCHEMA ... CASCADE) se ele ja existir")
    ap.add_argument("--snv", help="GeoJSON do SNV (opcional) para preencher km_inicial/km_final de RODOVIA")
    ap.add_argument("--report", default="rejeitados_acidentes.csv", help="CSV com os acidentes rejeitados")
    ap.add_argument("--so-ddl", metavar="ARQUIVO", help="apenas grava o DDL em ARQUIVO e sai (sem conectar)")
    a = ap.parse_args()

    if not re.fullmatch(r"[a-z_][a-z0-9_]*", a.schema):
        sys.exit("--schema invalido (use letras minusculas, numeros e _).")
    schema = a.schema

    if a.so_ddl:
        with open(a.so_ddl, "w", encoding="utf-8") as f:
            f.write(ddl_text(schema, pg15=True))
        print(f"DDL gravado em {a.so_ddl}")
        return

    if not a.db_url:
        sys.exit("Informe a conexao: --db-url ou variavel de ambiente DB_URL.")
    from sqlalchemy import create_engine
    eng = create_engine(a.db_url)

    exec_mode = a.modo == "executar"
    print(f"Modo: {'EXECUTAR (COMMIT)' if exec_mode else 'RELATORIO (ROLLBACK ao final)'}")
    t0 = time.time()
    report_rows = []

    conn = eng.connect()
    trans = conn.begin()
    try:
        versao = scalar(conn, "SHOW server_version_num")
        pg15 = int(versao) >= 150000
        existe = scalar(conn, f"SELECT count(*) FROM information_schema.schemata WHERE schema_name = '{schema}'")
        if existe:
            if exec_mode and not a.recriar:
                trans.rollback()
                sys.exit(f"ERRO: o schema {schema} ja existe. Use --recriar para apaga-lo e recarregar.")
            print(f"Schema {schema} existente sera recriado"
                  f"{'' if exec_mode else ' (apenas dentro da transacao de teste)'}.")
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        print(f"\n[0] Criando schema {schema}")
        conn.exec_driver_sql(ddl_text(schema, pg15))
        rej_motivos, rej_rows = carregar(conn, a, schema, report_rows)

        print("\n[9] Contagem final")
        tabelas = ["uf", "rodovia", "local_ocorrencia", "acidente", "tipo_acidente", "causa",
                   "acidente_tem_tipo", "acidente_tem_causa", "veiculo", "pessoa"]
        for t in tabelas:
            print(f"  {t:<22} {scalar(conn, f'SELECT count(*) FROM {schema}.{t}'):>10,}")

        if exec_mode:
            conn.exec_driver_sql(f"ANALYZE")  # estatisticas para o planner
            trans.commit()
        else:
            trans.rollback()
    except Exception:
        trans.rollback()
        raise
    finally:
        conn.close()

    print("\n=== RESUMO DA CARGA ===")
    for k, v in report_rows:
        print(f"  {k:<52} {v:>10,}")
    if rej_motivos:
        print("\n  Motivos de rejeicao:")
        for m, n in rej_motivos:
            print(f"    {m:<40} {n:>8,}")
    with open(a.report, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "motivo", "uf", "br", "km", "municipio"])
        w.writerows(rej_rows)
    print(f"\nRejeitados gravados em: {a.report} ({len(rej_rows):,} linhas)")
    print(f"Tempo total: {time.time() - t0:.1f}s")
    print("Resultado: " + ("DADOS GRAVADOS (COMMIT)." if exec_mode
                           else "simulacao concluida, nada foi gravado (ROLLBACK). Rode com --modo executar."))


if __name__ == "__main__":
    main()
