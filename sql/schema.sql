--
-- PostgreSQL database dump
--

\restrict NxfeL2YfabAK5jZmjPaCWbrcF8eaHJPKhjJPCNpH9w6CKtTnBSlEB6ETajJhe4E

-- Dumped from database version 18.6 (Ubuntu 18.6-0ubuntu0.26.04.1)
-- Dumped by pg_dump version 18.6 (Ubuntu 18.6-0ubuntu0.26.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: acidentes_brasil; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA acidentes_brasil;


ALTER SCHEMA acidentes_brasil OWNER TO postgres;

--
-- Name: gravidade_acidente; Type: TYPE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TYPE acidentes_brasil.gravidade_acidente AS ENUM (
    'Sem Vítimas',
    'Com Vítimas Feridas',
    'Com Vítimas Fatais',
    'Ignorado'
);


ALTER TYPE acidentes_brasil.gravidade_acidente OWNER TO postgres;

--
-- Name: gravidade_t; Type: TYPE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TYPE acidentes_brasil.gravidade_t AS ENUM (
    'Sem Vítimas',
    'Com Vítimas Feridas',
    'Com Vítimas Fatais',
    'Ignorado'
);


ALTER TYPE acidentes_brasil.gravidade_t OWNER TO postgres;

--
-- Name: papel_pessoa; Type: TYPE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TYPE acidentes_brasil.papel_pessoa AS ENUM (
    'Condutor',
    'Passageiro',
    'Pedestre'
);


ALTER TYPE acidentes_brasil.papel_pessoa OWNER TO postgres;

--
-- Name: papel_t; Type: TYPE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TYPE acidentes_brasil.papel_t AS ENUM (
    'Condutor',
    'Passageiro',
    'Pedestre'
);


ALTER TYPE acidentes_brasil.papel_t OWNER TO postgres;

--
-- Name: sexo_pessoa; Type: TYPE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TYPE acidentes_brasil.sexo_pessoa AS ENUM (
    'Masculino',
    'Feminino',
    'Inválido',
    'Não Informado'
);


ALTER TYPE acidentes_brasil.sexo_pessoa OWNER TO postgres;

--
-- Name: sexo_t; Type: TYPE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TYPE acidentes_brasil.sexo_t AS ENUM (
    'Masculino',
    'Feminino',
    'Inválido',
    'Não Informado'
);


ALTER TYPE acidentes_brasil.sexo_t OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: acidente; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.acidente (
    id_acidente bigint NOT NULL,
    id_local bigint NOT NULL,
    id_unidade bigint NOT NULL,
    classificacao_gravidade acidentes_brasil.gravidade_t NOT NULL,
    condicao_meteorologica character varying(50),
    data_ocorrencia date NOT NULL,
    fase_dia character varying(30) NOT NULL,
    horario time without time zone NOT NULL,
    latitude numeric(10,8),
    longitude numeric(11,8),
    sentido_via character varying(20) NOT NULL,
    tipo_pista character varying(30),
    tracado_via character varying(50),
    uso_solo_urbano boolean,
    CONSTRAINT acidente_condicao_meteorologica_check CHECK ((btrim((condicao_meteorologica)::text) <> ''::text)),
    CONSTRAINT acidente_fase_dia_check CHECK ((btrim((fase_dia)::text) <> ''::text)),
    CONSTRAINT acidente_latitude_check CHECK (((latitude >= ('-90'::integer)::numeric) AND (latitude <= (90)::numeric))),
    CONSTRAINT acidente_longitude_check CHECK (((longitude >= ('-180'::integer)::numeric) AND (longitude <= (180)::numeric))),
    CONSTRAINT acidente_sentido_via_check CHECK ((btrim((sentido_via)::text) <> ''::text)),
    CONSTRAINT acidente_tipo_pista_check CHECK ((btrim((tipo_pista)::text) <> ''::text)),
    CONSTRAINT acidente_tracado_via_check CHECK ((btrim((tracado_via)::text) <> ''::text))
);


ALTER TABLE acidentes_brasil.acidente OWNER TO postgres;

--
-- Name: acidente_tem_causa; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.acidente_tem_causa (
    id_tem_causa bigint NOT NULL,
    id_acidente bigint NOT NULL,
    id_causa bigint NOT NULL,
    causa_principal boolean NOT NULL
);


ALTER TABLE acidentes_brasil.acidente_tem_causa OWNER TO postgres;

--
-- Name: acidente_tem_causa_id_tem_causa_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.acidente_tem_causa ALTER COLUMN id_tem_causa ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.acidente_tem_causa_id_tem_causa_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: acidente_tem_tipo; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.acidente_tem_tipo (
    id_tem_tipo bigint NOT NULL,
    id_acidente bigint NOT NULL,
    id_tipo bigint NOT NULL,
    ordem integer NOT NULL,
    CONSTRAINT acidente_tem_tipo_ordem_check CHECK ((ordem > 0))
);


ALTER TABLE acidentes_brasil.acidente_tem_tipo OWNER TO postgres;

--
-- Name: acidente_tem_tipo_id_tem_tipo_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.acidente_tem_tipo ALTER COLUMN id_tem_tipo ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.acidente_tem_tipo_id_tem_tipo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: carga_metricas; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.carga_metricas (
    ord bigint NOT NULL,
    execucao timestamp without time zone NOT NULL,
    secao text NOT NULL,
    metrica text NOT NULL,
    valor bigint,
    observacao text
);


ALTER TABLE acidentes_brasil.carga_metricas OWNER TO postgres;

--
-- Name: carga_metricas_ord_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.carga_metricas ALTER COLUMN ord ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.carga_metricas_ord_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: carga_rejeitados; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.carga_rejeitados (
    execucao timestamp without time zone NOT NULL,
    id_acidente bigint,
    motivo text NOT NULL
);


ALTER TABLE acidentes_brasil.carga_rejeitados OWNER TO postgres;

--
-- Name: causa; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.causa (
    id_causa bigint NOT NULL,
    descricao character varying(150) NOT NULL
);


ALTER TABLE acidentes_brasil.causa OWNER TO postgres;

--
-- Name: causa_id_causa_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.causa ALTER COLUMN id_causa ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.causa_id_causa_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: local_ocorrencia; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.local_ocorrencia (
    id_local bigint NOT NULL,
    id_rodovia bigint NOT NULL,
    km numeric(6,1),
    municipio character varying(100),
    CONSTRAINT local_ocorrencia_km_check CHECK ((km >= (0)::numeric))
);


ALTER TABLE acidentes_brasil.local_ocorrencia OWNER TO postgres;

--
-- Name: local_ocorrencia_id_local_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.local_ocorrencia ALTER COLUMN id_local ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.local_ocorrencia_id_local_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: pessoa; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.pessoa (
    id_envolvido bigint NOT NULL,
    id_acidente bigint NOT NULL,
    id_veiculo bigint,
    id_pessoa bigint,
    estado_fisico character varying(30),
    idade integer,
    papel_no_acidente acidentes_brasil.papel_t,
    sexo acidentes_brasil.sexo_t,
    CONSTRAINT pessoa_idade_check CHECK ((idade >= '-1'::integer))
);


ALTER TABLE acidentes_brasil.pessoa OWNER TO postgres;

--
-- Name: pessoa_id_envolvido_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.pessoa ALTER COLUMN id_envolvido ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.pessoa_id_envolvido_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: rodovia; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.rodovia (
    id_rodovia bigint NOT NULL,
    uf character(2) NOT NULL,
    br integer NOT NULL,
    km_inicial numeric(6,1),
    km_final numeric(6,1),
    CONSTRAINT ck_rodovia_km CHECK ((km_final >= km_inicial)),
    CONSTRAINT rodovia_br_check CHECK ((br > 0)),
    CONSTRAINT rodovia_km_final_check CHECK ((km_final >= (0)::numeric)),
    CONSTRAINT rodovia_km_inicial_check CHECK ((km_inicial >= (0)::numeric))
);


ALTER TABLE acidentes_brasil.rodovia OWNER TO postgres;

--
-- Name: rodovia_id_rodovia_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.rodovia ALTER COLUMN id_rodovia ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.rodovia_id_rodovia_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tipo_acidente; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.tipo_acidente (
    id_tipo bigint NOT NULL,
    descricao character varying(150) NOT NULL
);


ALTER TABLE acidentes_brasil.tipo_acidente OWNER TO postgres;

--
-- Name: tipo_acidente_id_tipo_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.tipo_acidente ALTER COLUMN id_tipo ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.tipo_acidente_id_tipo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: uf; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.uf (
    sigla character(2) NOT NULL,
    nome character varying(30) NOT NULL,
    regiao character varying(12) NOT NULL,
    CONSTRAINT uf_regiao_check CHECK (((regiao)::text = ANY ((ARRAY['Norte'::character varying, 'Nordeste'::character varying, 'Centro-Oeste'::character varying, 'Sudeste'::character varying, 'Sul'::character varying])::text[])))
);


ALTER TABLE acidentes_brasil.uf OWNER TO postgres;

--
-- Name: unidade_prf; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.unidade_prf (
    id_unidade bigint NOT NULL,
    delegacia character varying(100),
    regional character varying(100),
    uop character varying(100),
    latitude_un numeric(10,8),
    longitude_un numeric(11,8),
    CONSTRAINT unidade_prf_latitude_un_check CHECK (((latitude_un >= ('-90'::integer)::numeric) AND (latitude_un <= (90)::numeric))),
    CONSTRAINT unidade_prf_longitude_un_check CHECK (((longitude_un >= ('-180'::integer)::numeric) AND (longitude_un <= (180)::numeric)))
);


ALTER TABLE acidentes_brasil.unidade_prf OWNER TO postgres;

--
-- Name: unidade_prf_id_unidade_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.unidade_prf ALTER COLUMN id_unidade ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.unidade_prf_id_unidade_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: veiculo; Type: TABLE; Schema: acidentes_brasil; Owner: postgres
--

CREATE TABLE acidentes_brasil.veiculo (
    id_veiculo bigint NOT NULL,
    id_acidente bigint NOT NULL,
    codigo_veiculo bigint,
    ano_fabricacao integer,
    marca character varying(50),
    tipo_veiculo character varying(50),
    CONSTRAINT veiculo_ano_fabricacao_check CHECK ((ano_fabricacao >= 1900))
);


ALTER TABLE acidentes_brasil.veiculo OWNER TO postgres;

--
-- Name: veiculo_id_veiculo_seq; Type: SEQUENCE; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE acidentes_brasil.veiculo ALTER COLUMN id_veiculo ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME acidentes_brasil.veiculo_id_veiculo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: acidente acidente_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente
    ADD CONSTRAINT acidente_pkey PRIMARY KEY (id_acidente);


--
-- Name: acidente_tem_causa acidente_tem_causa_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_causa
    ADD CONSTRAINT acidente_tem_causa_pkey PRIMARY KEY (id_tem_causa);


--
-- Name: acidente_tem_tipo acidente_tem_tipo_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_tipo
    ADD CONSTRAINT acidente_tem_tipo_pkey PRIMARY KEY (id_tem_tipo);


--
-- Name: carga_metricas carga_metricas_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.carga_metricas
    ADD CONSTRAINT carga_metricas_pkey PRIMARY KEY (ord);


--
-- Name: causa causa_descricao_key; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.causa
    ADD CONSTRAINT causa_descricao_key UNIQUE (descricao);


--
-- Name: causa causa_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.causa
    ADD CONSTRAINT causa_pkey PRIMARY KEY (id_causa);


--
-- Name: local_ocorrencia local_ocorrencia_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.local_ocorrencia
    ADD CONSTRAINT local_ocorrencia_pkey PRIMARY KEY (id_local);


--
-- Name: pessoa pessoa_id_pessoa_key; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.pessoa
    ADD CONSTRAINT pessoa_id_pessoa_key UNIQUE (id_pessoa);


--
-- Name: pessoa pessoa_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.pessoa
    ADD CONSTRAINT pessoa_pkey PRIMARY KEY (id_envolvido);


--
-- Name: rodovia rodovia_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.rodovia
    ADD CONSTRAINT rodovia_pkey PRIMARY KEY (id_rodovia);


--
-- Name: tipo_acidente tipo_acidente_descricao_key; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.tipo_acidente
    ADD CONSTRAINT tipo_acidente_descricao_key UNIQUE (descricao);


--
-- Name: tipo_acidente tipo_acidente_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.tipo_acidente
    ADD CONSTRAINT tipo_acidente_pkey PRIMARY KEY (id_tipo);


--
-- Name: uf uf_nome_key; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.uf
    ADD CONSTRAINT uf_nome_key UNIQUE (nome);


--
-- Name: uf uf_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.uf
    ADD CONSTRAINT uf_pkey PRIMARY KEY (sigla);


--
-- Name: unidade_prf unidade_prf_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.unidade_prf
    ADD CONSTRAINT unidade_prf_pkey PRIMARY KEY (id_unidade);


--
-- Name: rodovia uq_rodovia_uf_br; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.rodovia
    ADD CONSTRAINT uq_rodovia_uf_br UNIQUE (uf, br);


--
-- Name: acidente_tem_causa uq_tem_causa_par; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_causa
    ADD CONSTRAINT uq_tem_causa_par UNIQUE (id_acidente, id_causa);


--
-- Name: acidente_tem_tipo uq_tem_tipo_ordem; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_tipo
    ADD CONSTRAINT uq_tem_tipo_ordem UNIQUE (id_acidente, ordem);


--
-- Name: acidente_tem_tipo uq_tem_tipo_par; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_tipo
    ADD CONSTRAINT uq_tem_tipo_par UNIQUE (id_acidente, id_tipo);


--
-- Name: veiculo veiculo_codigo_veiculo_key; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.veiculo
    ADD CONSTRAINT veiculo_codigo_veiculo_key UNIQUE (codigo_veiculo);


--
-- Name: veiculo veiculo_pkey; Type: CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.veiculo
    ADD CONSTRAINT veiculo_pkey PRIMARY KEY (id_veiculo);


--
-- Name: ix_acidente_data; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_acidente_data ON acidentes_brasil.acidente USING btree (data_ocorrencia);


--
-- Name: ix_acidente_local; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_acidente_local ON acidentes_brasil.acidente USING btree (id_local);


--
-- Name: ix_acidente_unidade; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_acidente_unidade ON acidentes_brasil.acidente USING btree (id_unidade);


--
-- Name: ix_local_rodovia; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_local_rodovia ON acidentes_brasil.local_ocorrencia USING btree (id_rodovia);


--
-- Name: ix_pessoa_acidente; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_pessoa_acidente ON acidentes_brasil.pessoa USING btree (id_acidente);


--
-- Name: ix_pessoa_veiculo; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_pessoa_veiculo ON acidentes_brasil.pessoa USING btree (id_veiculo);


--
-- Name: ix_tem_causa_causa; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_tem_causa_causa ON acidentes_brasil.acidente_tem_causa USING btree (id_causa);


--
-- Name: ix_tem_tipo_tipo; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_tem_tipo_tipo ON acidentes_brasil.acidente_tem_tipo USING btree (id_tipo);


--
-- Name: ix_veiculo_acidente; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE INDEX ix_veiculo_acidente ON acidentes_brasil.veiculo USING btree (id_acidente);


--
-- Name: uq_local_ponto; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE UNIQUE INDEX uq_local_ponto ON acidentes_brasil.local_ocorrencia USING btree (id_rodovia, COALESCE(km, ('-1'::integer)::numeric), COALESCE(municipio, ''::character varying));


--
-- Name: uq_tem_causa_principal; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE UNIQUE INDEX uq_tem_causa_principal ON acidentes_brasil.acidente_tem_causa USING btree (id_acidente) WHERE causa_principal;


--
-- Name: uq_unidade_chave; Type: INDEX; Schema: acidentes_brasil; Owner: postgres
--

CREATE UNIQUE INDEX uq_unidade_chave ON acidentes_brasil.unidade_prf USING btree (COALESCE(regional, ''::character varying), COALESCE(delegacia, ''::character varying), COALESCE(uop, ''::character varying));


--
-- Name: acidente acidente_id_local_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente
    ADD CONSTRAINT acidente_id_local_fkey FOREIGN KEY (id_local) REFERENCES acidentes_brasil.local_ocorrencia(id_local);


--
-- Name: acidente acidente_id_unidade_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente
    ADD CONSTRAINT acidente_id_unidade_fkey FOREIGN KEY (id_unidade) REFERENCES acidentes_brasil.unidade_prf(id_unidade);


--
-- Name: acidente_tem_causa acidente_tem_causa_id_acidente_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_causa
    ADD CONSTRAINT acidente_tem_causa_id_acidente_fkey FOREIGN KEY (id_acidente) REFERENCES acidentes_brasil.acidente(id_acidente);


--
-- Name: acidente_tem_causa acidente_tem_causa_id_causa_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_causa
    ADD CONSTRAINT acidente_tem_causa_id_causa_fkey FOREIGN KEY (id_causa) REFERENCES acidentes_brasil.causa(id_causa);


--
-- Name: acidente_tem_tipo acidente_tem_tipo_id_acidente_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_tipo
    ADD CONSTRAINT acidente_tem_tipo_id_acidente_fkey FOREIGN KEY (id_acidente) REFERENCES acidentes_brasil.acidente(id_acidente);


--
-- Name: acidente_tem_tipo acidente_tem_tipo_id_tipo_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.acidente_tem_tipo
    ADD CONSTRAINT acidente_tem_tipo_id_tipo_fkey FOREIGN KEY (id_tipo) REFERENCES acidentes_brasil.tipo_acidente(id_tipo);


--
-- Name: local_ocorrencia local_ocorrencia_id_rodovia_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.local_ocorrencia
    ADD CONSTRAINT local_ocorrencia_id_rodovia_fkey FOREIGN KEY (id_rodovia) REFERENCES acidentes_brasil.rodovia(id_rodovia);


--
-- Name: pessoa pessoa_id_acidente_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.pessoa
    ADD CONSTRAINT pessoa_id_acidente_fkey FOREIGN KEY (id_acidente) REFERENCES acidentes_brasil.acidente(id_acidente);


--
-- Name: pessoa pessoa_id_veiculo_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.pessoa
    ADD CONSTRAINT pessoa_id_veiculo_fkey FOREIGN KEY (id_veiculo) REFERENCES acidentes_brasil.veiculo(id_veiculo);


--
-- Name: rodovia rodovia_uf_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.rodovia
    ADD CONSTRAINT rodovia_uf_fkey FOREIGN KEY (uf) REFERENCES acidentes_brasil.uf(sigla);


--
-- Name: veiculo veiculo_id_acidente_fkey; Type: FK CONSTRAINT; Schema: acidentes_brasil; Owner: postgres
--

ALTER TABLE ONLY acidentes_brasil.veiculo
    ADD CONSTRAINT veiculo_id_acidente_fkey FOREIGN KEY (id_acidente) REFERENCES acidentes_brasil.acidente(id_acidente);


--
-- PostgreSQL database dump complete
--

\unrestrict NxfeL2YfabAK5jZmjPaCWbrcF8eaHJPKhjJPCNpH9w6CKtTnBSlEB6ETajJhe4E

