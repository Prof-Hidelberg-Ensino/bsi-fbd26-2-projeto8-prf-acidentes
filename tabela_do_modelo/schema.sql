
CREATE SCHEMA acidentes_brasil;

CREATE TYPE acidentes_brasil.gravidade_acidente AS ENUM
    ('Sem Vítimas', 'Com Vítimas Feridas', 'Com Vítimas Fatais', 'Ignorado');
CREATE TYPE acidentes_brasil.papel_pessoa AS ENUM ('Condutor', 'Passageiro', 'Pedestre');
CREATE TYPE acidentes_brasil.sexo_pessoa  AS ENUM ('Masculino', 'Feminino', 'Inválido', 'Não Informado');

CREATE TABLE acidentes_brasil.uf (
    sigla  CHAR(2)     PRIMARY KEY,
    nome   VARCHAR(30) NOT NULL UNIQUE,
    regiao VARCHAR(12) NOT NULL
           CHECK (regiao IN ('Norte', 'Nordeste', 'Centro-Oeste', 'Sudeste', 'Sul'))
);

CREATE TABLE acidentes_brasil.rodovia (
    id_rodovia BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    uf         CHAR(2) NOT NULL REFERENCES acidentes_brasil.uf (sigla),
    br         INT     NOT NULL CHECK (br > 0),
    km_inicial NUMERIC(6,1) CHECK (km_inicial >= 0),
    km_final   NUMERIC(6,1) CHECK (km_final >= 0),
    CONSTRAINT uq_rodovia_uf_br UNIQUE (uf, br),
    CONSTRAINT ck_rodovia_km CHECK (km_final IS NULL OR km_inicial IS NULL OR km_final >= km_inicial)
);

CREATE TABLE acidentes_brasil.local_ocorrencia (
    id_local   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_rodovia BIGINT NOT NULL REFERENCES acidentes_brasil.rodovia (id_rodovia),
    km         NUMERIC(6,1) CHECK (km >= 0),
    municipio  VARCHAR(100)
);

ALTER TABLE acidentes_brasil.local_ocorrencia
    ADD CONSTRAINT uq_local UNIQUE NULLS NOT DISTINCT (id_rodovia, km, municipio);

CREATE TABLE acidentes_brasil.acidente (
    id_acidente            BIGINT PRIMARY KEY,
    id_local               BIGINT NOT NULL REFERENCES acidentes_brasil.local_ocorrencia (id_local),
    classificacao_gravidade acidentes_brasil.gravidade_acidente NOT NULL,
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

CREATE TABLE acidentes_brasil.tipo_acidente (
    id_tipo   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    descricao VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE acidentes_brasil.causa (
    id_causa  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    descricao VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE acidentes_brasil.acidente_tem_tipo (
    id_tem_tipo BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente BIGINT NOT NULL REFERENCES acidentes_brasil.acidente (id_acidente),
    id_tipo     BIGINT NOT NULL REFERENCES acidentes_brasil.tipo_acidente (id_tipo),
    ordem       INT    NOT NULL CHECK (ordem >= 1),
    CONSTRAINT uq_tem_tipo_tipo  UNIQUE (id_acidente, id_tipo),
    CONSTRAINT uq_tem_tipo_ordem UNIQUE (id_acidente, ordem)
);

CREATE TABLE acidentes_brasil.acidente_tem_causa (
    id_tem_causa    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente     BIGINT  NOT NULL REFERENCES acidentes_brasil.acidente (id_acidente),
    id_causa        BIGINT  NOT NULL REFERENCES acidentes_brasil.causa (id_causa),
    causa_principal BOOLEAN NOT NULL,
    CONSTRAINT uq_tem_causa UNIQUE (id_acidente, id_causa)
);
CREATE UNIQUE INDEX uq_tem_causa_principal
    ON acidentes_brasil.acidente_tem_causa (id_acidente) WHERE causa_principal;

CREATE TABLE acidentes_brasil.veiculo (
    id_veiculo     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente    BIGINT NOT NULL REFERENCES acidentes_brasil.acidente (id_acidente),
    codigo_veiculo BIGINT UNIQUE,
    ano_fabricacao INT CHECK (ano_fabricacao >= 1900),
    marca          VARCHAR(50),
    tipo_veiculo   VARCHAR(50)
);

CREATE TABLE acidentes_brasil.pessoa (
    id_envolvido      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_acidente       BIGINT NOT NULL REFERENCES acidentes_brasil.acidente (id_acidente),
    id_veiculo        BIGINT REFERENCES acidentes_brasil.veiculo (id_veiculo),
    id_pessoa         BIGINT UNIQUE,
    estado_fisico     VARCHAR(30),
    idade             INT CHECK (idade = -1 OR idade BETWEEN 0 AND 120),
    papel_no_acidente acidentes_brasil.papel_pessoa,
    sexo              acidentes_brasil.sexo_pessoa
);

CREATE INDEX ix_acidente_local       ON acidentes_brasil.acidente (id_local);
CREATE INDEX ix_acidente_data        ON acidentes_brasil.acidente (data_ocorrencia);
CREATE INDEX ix_tem_tipo_tipo        ON acidentes_brasil.acidente_tem_tipo (id_tipo);
CREATE INDEX ix_tem_causa_causa      ON acidentes_brasil.acidente_tem_causa (id_causa);
CREATE INDEX ix_veiculo_acidente     ON acidentes_brasil.veiculo (id_acidente);
CREATE INDEX ix_pessoa_acidente      ON acidentes_brasil.pessoa (id_acidente);
CREATE INDEX ix_pessoa_veiculo       ON acidentes_brasil.pessoa (id_veiculo);
