#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Preenche BR e KM NULOS/VAZIOS da staging da PRF (somente Nordeste) a partir de
uf + municipio + latitude + longitude.

Premissa: `uf` já está preenchida. O script nunca altera uf, municipio, latitude
nem longitude.

Para cada linha com br OU km vazio:

  1. VALIDAÇÃO  A coordenada (latitude, longitude) cai em qual município da malha do IBGE?
                - o nome precisa bater com a coluna `municipio` (sem acento/caixa;
                  tolera pequena diferença de grafia e coordenada a até --mun-tol-m
                  da divisa) E
                - a UF do município precisa ser igual à `uf` da linha.
                Se não bater, a linha NÃO é alterada (a coordenada não é confiável
                para esse município).
  2. BR         Trecho do SNV mais próximo da coordenada (até --max-dist metros),
                restrito à `uf` da linha.
                - se o km existe, só vale BR cujo trecho cobre esse km (±--km-tol);
                - duas BRs quase à mesma distância (< --ambig-margin) -> BR_AMBIGUA
                  (não preenche, para não chutar em cruzamentos).
                - se a br já existe, ela é mantida: o script apenas confere se a
                  rodovia passa a até --max-dist da coordenada e usa o trecho dela.
  3. KM         km = km_ini + fração * (km_fim - km_ini), onde a fração é a posição
                da coordenada projetada sobre a linha do trecho.
                Premissa: a geometria de cada trecho do SNV vai do km inicial ao final.

SEGURANÇA / ESTRUTURA DA TABELA
    - Sem ALTER TABLE, sem colunas novas, sem mexer na chave.
    - O único comando sobre a tabela é UPDATE de br e km, e SOMENTE onde estão
      vazios (valor existente nunca é sobrescrito). Tabela auxiliar é TEMPORARY.
    - Dois modos:
        --modo relatorio  (padrão)  calcula, gera o CSV e NÃO grava no banco
        --modo executar             gera o CSV e aplica o UPDATE

Status no relatório:
    OK_COMPLETO          todas as colunas vazias (br e/ou km) foram determinadas
    OK_PARCIAL           só parte foi determinada (ver coluna motivo)
    NADA_A_PREENCHER     br e km já preenchidos
    MUN_DIVERGE          município da coordenada != coluna municipio
    UF_DIVERGE           UF do município da coordenada != coluna uf
    SEM_POLIGONO         coordenada fora de qualquer município da malha
    SEM_MUNICIPIO        linha sem nome de município
    COORD_INVALIDA       latitude/longitude nulas ou fora do Brasil
    UF_VAZIA             uf vazia (linha ignorada)
    FORA_NORDESTE        uf fora das UFs permitidas (--ufs)
    LONGE_DO_EIXO        nenhum trecho a até --max-dist metros
    BR_AMBIGUA           duas ou mais BRs candidatas a distâncias parecidas
    BR_KM_INCOMPATIVEL   nenhuma BR próxima cobre o km informado
    SEM_TRECHO_UF        uf sem trechos no SNV filtrado

Linhas com a mesma combinação (uf, br, km, municipio, latitude, longitude) são
calculadas uma única vez (a tabela é por PESSOA: um acidente `id` aparece em várias
linhas, todas com o mesmo local).

DESEMPATE POR VIZINHOS (coluna `metodo` = vizinhos)
    Em trechos onde duas BRs coincidem (concorrência: 101/230, 324/420, 122/428 ...)
    a geometria não decide. Nesses casos o script olha os acidentes JÁ preenchidos da
    própria tabela a até --vote-radius metros: se pelo menos --vote-min acidentes
    apontam para uma das BRs candidatas e ela tem >= --vote-share dos votos, ela é usada.

DIAGNÓSTICO (colunas dist_mais_proxima_m / br_mais_proxima)
    Para LONGE_DO_EIXO, informa a rodovia mais próxima até --diag-dist metros, para
    você decidir se vale aumentar --max-dist / usar --tipos ALL ou se o acidente
    realmente não foi em rodovia federal (vias urbanas/estaduais).

Arquivos de entrada:
    --geojson     SNV (rodovias_Geo.json)
    --municipios  malha municipal do IBGE (.shp, .gpkg ou .geojson) com nome do
                  município e sigla da UF (ou código CD_MUN)

Dependências:
    pip install geopandas shapely pandas numpy sqlalchemy pyogrio psycopg2-binary

Uso:
    export DB_URL="postgresql+psycopg2://user:senha@localhost:5432/prf"
    python normaliza_br_km.py --municipios /caminho/BR_Municipios.shp                  # relatório
    python normaliza_br_km.py --municipios /caminho/BR_Municipios.shp --modo executar  # real
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import time
import unicodedata
from difflib import SequenceMatcher

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import LineString
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

DEFAULT_GEOJSON = (
    "/home/kauan-teles/Documentos/2026.2/Fundamentos_de_Banco_de_Dados/"
    "Projeto/normalizacao/rodovias_Geo.json"
)
CRS_GEO = "EPSG:4674"      # SIRGAS 2000 (graus)
CRS_METRIC = "EPSG:5880"   # SIRGAS 2000 / Brazil Polyconic (metros)

LAT_MIN, LAT_MAX = -34.0, 6.0
LON_MIN, LON_MAX = -74.5, -34.0

NORDESTE = "MA,PI,CE,RN,PB,PE,AL,SE,BA"
TODAS="AC,AL,AM,AP,BA,CE,DF,ES,GO,MA,MG,MS,MT,PA,PB,PE,PI,PR,RJ,RN,RO,RR,RS,SC,SE,SP,TO"
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
BLANKS = {"", "NAN", "NONE", "NULL", "NA", "<NA>"}

UF_POR_CODIGO = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}

log = logging.getLogger("normaliza_br_km")


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def norm_name(s) -> str:
    """Maiúsculas, sem acento, só letras/dígitos separados por 1 espaço."""
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^A-Za-z0-9]+", " ", s.upper())
    return re.sub(r"\s+", " ", s).strip()


def _single_line(geom) -> LineString | None:
    """MultiLineString -> LineString preservando a ORDEM/ORIENTAÇÃO do arquivo."""
    if geom is None or geom.is_empty:
        return None
    if geom.geom_type == "LineString":
        return geom
    if geom.geom_type == "MultiLineString":
        coords = [c for part in geom.geoms for c in part.coords]
        return LineString(coords) if len(coords) >= 2 else None
    return None


# --------------------------------------------------------------------------- #
# Carga: municípios (IBGE) e SNV
# --------------------------------------------------------------------------- #
def load_municipios(path: str, col_nome: str | None, col_uf: str | None) -> gpd.GeoDataFrame:
    t0 = time.time()
    g = gpd.read_file(path)
    if g.crs is None:
        g = g.set_crs(CRS_GEO)
    g = g.to_crs(CRS_METRIC)

    def pick(cands, explicit):
        if explicit:
            if explicit not in g.columns:
                raise ValueError(f"Coluna '{explicit}' não existe na malha. Colunas: {list(g.columns)}")
            return explicit
        for c in cands:
            if c in g.columns:
                return c
        return None

    c_nome = pick(["NM_MUN", "NM_MUNICIP", "NM_MUNICÍPIO", "NOME", "NOME_MUN", "name", "municipio"], col_nome)
    if c_nome is None:
        raise ValueError(f"Não achei a coluna do nome do município. Colunas: {list(g.columns)}. Use --col-mun-nome.")
    c_uf = pick(["SIGLA_UF", "SIGLA", "UF", "uf", "NM_UF_SIGLA"], col_uf)

    if c_uf is not None:
        uf = g[c_uf].astype(str).str.strip().str.upper()
    elif "CD_MUN" in g.columns:
        uf = g["CD_MUN"].astype(str).str[:2].map(UF_POR_CODIGO)
    else:
        raise ValueError(f"Não achei a coluna da UF. Colunas: {list(g.columns)}. Use --col-mun-uf.")

    out = gpd.GeoDataFrame({
        "mun_nome": g[c_nome].astype(str).to_numpy(),
        "mun_norm": g[c_nome].map(norm_name).to_numpy(),
        "uf_ibge": uf.to_numpy(),
    }, geometry=g.geometry.to_numpy(), crs=CRS_METRIC)
    out = out[out.geometry.notna() & ~out.geometry.is_empty].reset_index(drop=True)
    log.info("Municípios: %d polígonos (nome=%s, uf=%s) em %.1fs",
             len(out), c_nome, c_uf or "CD_MUN", time.time() - t0)
    return out


def load_snv(path: str, tipos: set[str] | None, ufs: set[str]) -> dict[str, gpd.GeoDataFrame]:
    """Retorna {uf: GeoDataFrame(seg_id, br, km_ini, km_fim, geometry=linha em metros)}."""
    t0 = time.time()
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs(CRS_GEO)
    gdf = gdf.to_crs(CRS_METRIC)

    needed = ["id_snv", "Codigo_BR", "Unidade_Federacao",
              "Quilometragem_Inicio", "Quilometragem_Fim", "Sigla_Tipo_Trecho"]
    missing = [c for c in needed if c not in gdf.columns]
    if missing:
        raise ValueError(f"Colunas ausentes no SNV: {missing}")
    if tipos:
        gdf = gdf[gdf["Sigla_Tipo_Trecho"].isin(tipos)]

    k1 = pd.to_numeric(gdf["Quilometragem_Inicio"], errors="coerce")
    k2 = pd.to_numeric(gdf["Quilometragem_Fim"], errors="coerce")
    df = pd.DataFrame({
        "seg_id": gdf["id_snv"].astype("int64").to_numpy(),
        "uf": gdf["Unidade_Federacao"].astype(str).str.strip().str.upper().to_numpy(),
        "br": pd.to_numeric(gdf["Codigo_BR"], errors="coerce").to_numpy(),
        "km_ini": np.minimum(k1, k2).to_numpy(),
        "km_fim": np.maximum(k1, k2).to_numpy(),
        "line": [_single_line(g) for g in gdf.geometry],
    }).dropna(subset=["br", "km_ini", "km_fim", "line"])
    df["br"] = df["br"].astype(int)
    df = df[df["uf"].isin(ufs)]

    by_uf: dict[str, gpd.GeoDataFrame] = {}
    for uf, g in df.groupby("uf"):
        g = g.reset_index(drop=True)
        by_uf[uf] = gpd.GeoDataFrame(
            g[["seg_id", "br", "km_ini", "km_fim"]],
            geometry=gpd.GeoSeries(g["line"].to_list(), crs=CRS_METRIC))
    log.info("SNV: %d trechos em %d UFs, carregados em %.1fs", len(df), len(by_uf), time.time() - t0)
    return by_uf


# --------------------------------------------------------------------------- #
# Núcleo
# --------------------------------------------------------------------------- #
def vote_br(point, cand_brs: set[int], K: gpd.GeoDataFrame | None, a):
    """Desempate: BR mais frequente entre acidentes já preenchidos perto do ponto."""
    if K is None or K.empty:
        return None
    idx = K.sindex.query(point.buffer(a.vote_radius), predicate="intersects")
    if len(idx) == 0:
        return None
    sub = K.iloc[idx]
    sub = sub[sub["br"].isin(cand_brs)]
    if sub.empty:
        return None
    tot = sub.groupby("br")["w"].sum().sort_values(ascending=False)
    total, win = float(tot.sum()), int(tot.index[0])
    share = float(tot.iloc[0]) / total
    if total >= a.vote_min and share >= a.vote_share:
        return win, int(total), share
    return None


def process(df: pd.DataFrame, mun: gpd.GeoDataFrame, segs_uf: dict[str, gpd.GeoDataFrame],
            a, known: dict[str, gpd.GeoDataFrame] | None = None) -> pd.DataFrame:
    n = len(df)
    known = known or {}

    # ---- campos originais ----
    uf = df["uf"].astype("string").str.strip().str.upper().fillna("").to_numpy(dtype=object)
    uf = np.array(["" if u in BLANKS else u for u in uf], dtype=object)
    br = pd.to_numeric(df["br"], errors="coerce").to_numpy(dtype=float)
    km = pd.to_numeric(df["km"].astype(str).str.replace(",", ".", regex=False),
                       errors="coerce").to_numpy(dtype=float)
    mun_staging = df["municipio"].astype("string").fillna("").to_numpy(dtype=object)
    name_norm = np.array([norm_name(x) for x in mun_staging], dtype=object)
    lat = pd.to_numeric(df["latitude"].astype(str).str.replace(",", ".", regex=False),
                        errors="coerce").to_numpy(dtype=float)
    lon = pd.to_numeric(df["longitude"].astype(str).str.replace(",", ".", regex=False),
                        errors="coerce").to_numpy(dtype=float)

    need_br = np.isnan(br)
    need_km = np.isnan(km)
    need_any = need_br | need_km

    valid_coord = (~np.isnan(lat) & ~np.isnan(lon) & (lat >= LAT_MIN) & (lat <= LAT_MAX)
                   & (lon >= LON_MIN) & (lon <= LON_MAX))
    has_name = name_norm != ""
    uf_ok = np.isin(uf, list(a.ufs_set))

    status = np.full(n, "", dtype=object)
    motivo = np.full(n, "", dtype=object)
    mun_ibge = np.full(n, "", dtype=object)
    uf_ibge = np.full(n, "", dtype=object)
    mun_score = np.full(n, np.nan)
    br_new = np.full(n, np.nan)
    km_new = np.full(n, np.nan)
    dist_eixo = np.full(n, np.nan)
    id_snv = np.full(n, np.nan)
    fail = np.full(n, "", dtype=object)
    metodo = np.full(n, "", dtype=object)
    dist_prox = np.full(n, np.nan)
    br_prox = np.full(n, np.nan)

    status[~need_any] = "NADA_A_PREENCHER"
    elig = need_any
    status[elig & (uf == "")] = "UF_VAZIA"
    elig &= uf != ""
    status[elig & ~uf_ok] = "FORA_NORDESTE"
    elig &= uf_ok
    status[elig & ~valid_coord] = "COORD_INVALIDA"
    elig &= valid_coord
    status[elig & ~has_name] = "SEM_MUNICIPIO"
    elig &= has_name

    # ---- 1) validação do município ----
    pos_arr = np.where(elig)[0]
    mun_ok = np.zeros(n, dtype=bool)
    if len(pos_arr):
        cols = ["mun_nome", "mun_norm", "uf_ibge", "geometry"]
        pts = gpd.GeoDataFrame({"pos": pos_arr},
                               geometry=gpd.points_from_xy(lon[pos_arr], lat[pos_arr], crs=CRS_GEO)
                               ).to_crs(CRS_METRIC)
        j = gpd.sjoin(pts, mun[cols], how="left", predicate="within")
        j = j[~j.index.duplicated(keep="first")]

        unm = j.index[j["mun_norm"].isna()]
        if len(unm):  # ponto levemente fora de polígono (litoral/divisa)
            jn = gpd.sjoin_nearest(pts.loc[unm], mun[cols], how="inner", max_distance=a.mun_tol_m)
            jn = jn[~jn.index.duplicated(keep="first")]
            for c in ("mun_nome", "mun_norm", "uf_ibge"):
                j.loc[jn.index, c] = jn[c].to_numpy()

        cache: dict[tuple[str, str], float] = {}

        def sim(x: str, y: str) -> float:
            if x == y:
                return 1.0
            k = (x, y)
            if k not in cache:
                cache[k] = SequenceMatcher(None, x, y).ratio()
            return cache[k]

        div_local = []
        for loc, row in j.iterrows():
            i = int(row["pos"])
            if pd.isna(row["mun_norm"]):
                status[i] = "SEM_POLIGONO"
                continue
            mun_ibge[i], uf_ibge[i] = row["mun_nome"], row["uf_ibge"]
            s = sim(name_norm[i], row["mun_norm"])
            mun_score[i] = round(s, 3)
            if s >= a.fuzzy:
                mun_ok[i] = True
                if s < 1.0:
                    motivo[i] = "municipio por similaridade"
            else:
                status[i] = "MUN_DIVERGE"
                div_local.append(loc)

        # Divergentes: o município da staging está a até --mun-tol-m da coordenada? (divisa)
        if div_local:
            names = {name_norm[int(pts.loc[l, "pos"])] for l in div_local}
            sub = mun[mun["mun_norm"].isin(names)][cols]
            if len(sub):
                jb = gpd.sjoin_nearest(pts.loc[div_local], sub, how="inner",
                                       max_distance=a.mun_tol_m, distance_col="d_borda")
                jb = jb[~jb.index.duplicated(keep="first")]
                # garante que o candidato tem a mesma UF da linha (homônimos em outras UFs)
                for loc, row in jb.iterrows():
                    i = int(row["pos"])
                    if row["mun_norm"] == name_norm[i] and row["uf_ibge"] == uf[i]:
                        mun_ok[i] = True
                        status[i] = ""
                        mun_ibge[i], uf_ibge[i] = row["mun_nome"], row["uf_ibge"]
                        mun_score[i] = 1.0
                        motivo[i] = f"municipio na divisa (a {row['d_borda']:.0f} m)"

        # UF da linha precisa ser a do município onde a coordenada cai
        bad_uf = mun_ok & (uf != uf_ibge)
        status[bad_uf] = "UF_DIVERGE"
        motivo[bad_uf] = [f"staging={u} coordenada={v}" for u, v in zip(uf[bad_uf], uf_ibge[bad_uf])]
        mun_ok &= ~bad_uf

    # ---- 2) BR e 3) KM ----
    road_rows = np.where(mun_ok)[0]
    if len(road_rows):
        road_df = pd.DataFrame({"pos": road_rows, "uf": uf[road_rows]})
        for uf_f, grp in road_df.groupby("uf"):
            rows = grp["pos"].to_numpy()
            sg = segs_uf.get(uf_f)
            if sg is None:
                fail[rows] = "SEM_TRECHO_UF"
                continue

            P = gpd.GeoDataFrame({"pos": rows},
                                 geometry=gpd.points_from_xy(lon[rows], lat[rows], crs=CRS_GEO)
                                 ).to_crs(CRS_METRIC)
            B = P.copy()
            B["geometry"] = P.geometry.buffer(a.max_dist)
            pairs = gpd.sjoin(B, sg[["seg_id", "br", "km_ini", "km_fim", "geometry"]],
                              how="inner", predicate="intersects")
            if pairs.empty:
                fail[rows] = "LONGE_DO_EIXO"
                continue

            pt = P.geometry.loc[pairs.index].to_numpy()
            ln = sg.geometry.loc[pairs["index_right"]].to_numpy()
            dist = shapely.distance(pt, ln)
            frac = shapely.line_locate_point(ln, pt, normalized=True)
            k_ini = pairs["km_ini"].to_numpy()
            k_fim = pairs["km_fim"].to_numpy()
            cand = pd.DataFrame({
                "pos": pairs["pos"].to_numpy(),
                "seg_id": pairs["seg_id"].to_numpy(),
                "br": pairs["br"].to_numpy(),
                "km_ini": k_ini, "km_fim": k_fim,
                "dist": dist,
                "km_at": k_ini + frac * (k_fim - k_ini),
            })
            cand = cand[cand["dist"] <= a.max_dist].sort_values("dist")
            best = cand.drop_duplicates(["pos", "br"])  # trecho mais próximo de cada BR

            pgeom = dict(zip(P["pos"].to_numpy(), P.geometry.to_numpy()))
            seen = set()
            for pos, g in best.groupby("pos", sort=False):
                i = int(pos)
                seen.add(i)
                if not np.isnan(br[i]):                       # BR já informada: confere e usa p/ km
                    h = g[g["br"] == int(br[i])]
                    if h.empty:
                        fail[i] = "LONGE_DO_EIXO"
                        motivo[i] = f"BR-{int(br[i])} nao passa a ate {a.max_dist:.0f} m da coordenada"
                        continue
                    row = h.iloc[0]
                else:                                         # descobrir a BR
                    h = g
                    if not np.isnan(km[i]):
                        h = g[(km[i] >= g["km_ini"] - a.km_tol) & (km[i] <= g["km_fim"] + a.km_tol)]
                        if h.empty:
                            fail[i] = "BR_KM_INCOMPATIVEL"
                            motivo[i] = "BRs proximas: " + ",".join(str(int(x)) for x in g["br"].head(4))
                            continue
                    h = h.sort_values("dist")
                    metodo[i] = "geometria"
                    if len(h) > 1 and (h.iloc[1]["dist"] - h.iloc[0]["dist"]) < a.ambig_margin:
                        cands = h[h["dist"] - h.iloc[0]["dist"] < a.ambig_margin]
                        v = vote_br(pgeom[i], {int(x) for x in cands["br"]}, known.get(uf_f), a)
                        if v is None:
                            fail[i] = "BR_AMBIGUA"
                            motivo[i] = "candidatas: " + ",".join(str(int(x)) for x in cands["br"].head(4))
                            metodo[i] = ""
                            continue
                        win, nv, share = v
                        row = cands[cands["br"] == win].iloc[0]
                        metodo[i] = "vizinhos"
                        motivo[i] = (f"desempate por vizinhos: BR-{win} "
                                     f"({nv} acidentes, {share:.0%}); candidatas: "
                                     + ",".join(str(int(x)) for x in cands["br"].head(4)))
                    else:
                        row = h.iloc[0]
                    br_new[i] = int(row["br"])
                dist_eixo[i] = round(float(row["dist"]), 1)
                id_snv[i] = row["seg_id"]
                if need_km[i]:
                    km_new[i] = round(float(row["km_at"]), 1)

            for i in rows:
                if int(i) not in seen and not fail[i]:
                    fail[i] = "LONGE_DO_EIXO"
                    motivo[i] = f"nenhum trecho a ate {a.max_dist:.0f} m"

    # ---- diagnóstico: rodovia mais próxima para quem ficou LONGE_DO_EIXO ----
    far = np.where(mun_ok & (fail == "LONGE_DO_EIXO"))[0]
    if len(far) and a.diag_dist > 0:
        fdf = pd.DataFrame({"pos": far, "uf": uf[far]})
        for uf_f, grp in fdf.groupby("uf"):
            sg = segs_uf.get(uf_f)
            if sg is None:
                continue
            rr = grp["pos"].to_numpy()
            P = gpd.GeoDataFrame({"pos": rr},
                                 geometry=gpd.points_from_xy(lon[rr], lat[rr], crs=CRS_GEO)
                                 ).to_crs(CRS_METRIC)
            jn = gpd.sjoin_nearest(P, sg[["br", "geometry"]], how="inner",
                                   max_distance=a.diag_dist, distance_col="d")
            jn = jn[~jn.index.duplicated(keep="first")]
            for _, r in jn.iterrows():
                dist_prox[int(r["pos"])] = round(float(r["d"]), 0)
                br_prox[int(r["pos"])] = int(r["br"])

    # ---- status final ----
    for i in np.where(mun_ok)[0]:
        filled = []
        if not np.isnan(br_new[i]):
            filled.append("br")
        if not np.isnan(km_new[i]):
            filled.append("km")
        missing = [c for c, m in (("br", need_br[i]), ("km", need_km[i])) if m]
        if len(filled) == len(missing):
            status[i] = "OK_COMPLETO"
        elif filled:
            status[i] = "OK_PARCIAL"
            motivo[i] = (motivo[i] + "; " if motivo[i] else "") + \
                f"nao determinado: {','.join(sorted(set(missing) - set(filled)))}"
        else:
            status[i] = fail[i] or "NAO_DETERMINADO"

    return pd.DataFrame({
        "id": df["id"].to_numpy(),
        "uf": uf, "municipio": mun_staging, "br": br, "km": km,
        "latitude": lat, "longitude": lon,
        "mun_ibge": mun_ibge, "uf_ibge": uf_ibge, "mun_score": mun_score,
        "br_new": br_new, "km_new": km_new,
        "dist_eixo_m": dist_eixo, "id_snv": id_snv, "metodo": metodo,
        "dist_mais_proxima_m": dist_prox, "br_mais_proxima": br_prox,
        "status": status, "motivo": motivo,
    })


# --------------------------------------------------------------------------- #
# Banco de dados (somente UPDATE de br e km vazios)
# --------------------------------------------------------------------------- #
def bulk_update(conn: Connection, table: str, res: pd.DataFrame, tmp: str) -> int:
    upd = res.loc[res["br_new"].notna() | res["km_new"].notna(), ["id", "br_new", "km_new"]].copy()
    if upd.empty:
        return 0
    # `id` identifica o ACIDENTE (várias pessoas por acidente): todas as linhas do mesmo
    # id compartilham o local. Se por qualquer motivo um id tiver resultados diferentes,
    # ele é descartado (não atualiza) para não gravar valor ambíguo.
    nun = upd.groupby("id")[["br_new", "km_new"]].nunique(dropna=False).max(axis=1)
    bad = nun[nun > 1].index
    if len(bad):
        log.warning("%d ids com resultados conflitantes foram ignorados no UPDATE", len(bad))
        upd = upd[~upd["id"].isin(bad)]
    upd = upd.drop_duplicates("id")
    upd["br_new"] = upd["br_new"].map(lambda v: None if pd.isna(v) else str(int(v)))
    upd["km_new"] = upd["km_new"].astype(float)
    if upd.empty:
        return 0

    conn.execute(text(f"DROP TABLE IF EXISTS {tmp}"))
    conn.execute(text(
        f"CREATE TEMPORARY TABLE {tmp} (id BIGINT, br_new VARCHAR(10), km_new NUMERIC(10,2))"))
    upd.to_sql(tmp, conn, if_exists="append", index=False, method="multi", chunksize=4000)
    conn.execute(text(f"CREATE INDEX idx_{tmp}_id ON {tmp} (id)"))

    d = conn.dialect.name
    if d == "postgresql":
        sql = f"""
            UPDATE {table} AS t SET
              br = CASE WHEN (t.br IS NULL OR TRIM(t.br) = '') AND s.br_new IS NOT NULL THEN s.br_new ELSE t.br END,
              km = CASE WHEN t.km IS NULL AND s.km_new IS NOT NULL THEN s.km_new ELSE t.km END
            FROM {tmp} AS s WHERE t.id = s.id"""
    elif d in ("mysql", "mariadb"):
        sql = f"""
            UPDATE {table} t JOIN {tmp} s ON t.id = s.id SET
              t.br = CASE WHEN (t.br IS NULL OR TRIM(t.br) = '') AND s.br_new IS NOT NULL THEN s.br_new ELSE t.br END,
              t.km = CASE WHEN t.km IS NULL AND s.km_new IS NOT NULL THEN s.km_new ELSE t.km END"""
    else:  # SQLite / genérico
        sql = f"""
            UPDATE {table} SET
              br = CASE WHEN (br IS NULL OR TRIM(br) = '') AND (SELECT br_new FROM {tmp} s WHERE s.id = {table}.id) IS NOT NULL
                        THEN (SELECT br_new FROM {tmp} s WHERE s.id = {table}.id) ELSE br END,
              km = CASE WHEN km IS NULL AND (SELECT km_new FROM {tmp} s WHERE s.id = {table}.id) IS NOT NULL
                        THEN (SELECT km_new FROM {tmp} s WHERE s.id = {table}.id) ELSE km END
            WHERE id IN (SELECT id FROM {tmp})"""
    conn.execute(text(sql))
    conn.execute(text(f"DROP TABLE {tmp}"))
    return len(upd)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def run(engine: Engine, a) -> None:
    mun = load_municipios(a.municipios, a.col_mun_nome, a.col_mun_uf)
    tipos = None if a.tipos.upper() == "ALL" else {t.strip() for t in a.tipos.split(",")}
    segs_uf = load_snv(a.geojson, tipos, a.ufs_set)

    ufs_sql = ",".join(f"'{u}'" for u in sorted(a.ufs_set))
    q = (f"SELECT id, uf, br, km, municipio, latitude, longitude FROM {a.table} "
         f"WHERE (br IS NULL OR km IS NULL OR TRIM(br) = '') "
         f"AND UPPER(TRIM(uf)) IN ({ufs_sql})")
    with engine.connect() as conn:
        df = pd.read_sql(text(q), conn)
    log.info("Linhas com br/km vazios (UFs %s): %d", ",".join(sorted(a.ufs_set)), len(df))
    if df.empty:
        return

    # Acidentes já preenchidos (br conhecida) -> usados no desempate por vizinhos
    known: dict[str, gpd.GeoDataFrame] = {}
    if a.vote_min > 0:
        kq = (f"SELECT uf, br, latitude, longitude, COUNT(DISTINCT id) AS w FROM {a.table} "
              f"WHERE br IS NOT NULL AND TRIM(br) <> '' AND latitude IS NOT NULL "
              f"AND longitude IS NOT NULL AND UPPER(TRIM(uf)) IN ({ufs_sql}) "
              f"GROUP BY uf, br, latitude, longitude")
        with engine.connect() as conn:
            kd = pd.read_sql(text(kq), conn)
        kd["uf"] = kd["uf"].astype(str).str.strip().str.upper()
        kd["br"] = pd.to_numeric(kd["br"], errors="coerce")
        kd["latitude"] = pd.to_numeric(kd["latitude"], errors="coerce")
        kd["longitude"] = pd.to_numeric(kd["longitude"], errors="coerce")
        kd = kd.dropna(subset=["br", "latitude", "longitude"])
        kd["br"] = kd["br"].astype(int)
        for uf_k, g in kd.groupby("uf"):
            known[uf_k] = gpd.GeoDataFrame(
                {"br": g["br"].to_numpy(), "w": g["w"].to_numpy(dtype=float)},
                geometry=gpd.points_from_xy(g["longitude"], g["latitude"], crs=CRS_GEO)
            ).to_crs(CRS_METRIC)
        log.info("Pontos já preenchidos para desempate: %d", len(kd))

    # Calcula só as combinações únicas e expande para todas as linhas
    key_cols = ["uf", "br", "km", "municipio", "latitude", "longitude"]
    df["_k"] = df.groupby(key_cols, dropna=False, sort=False).ngroup()
    uniq = df.drop_duplicates("_k")
    log.info("Combinações únicas a calcular: %d", len(uniq))

    t0 = time.time()
    res_u = process(uniq.drop(columns="_k"), mun, segs_uf, a, known)
    res_u["_k"] = uniq["_k"].to_numpy()
    res = df[["id", "_k"]].merge(res_u.drop(columns="id"), on="_k", how="left").drop(columns="_k")
    log.info("Processado em %.1fs | %s", time.time() - t0, res["status"].value_counts().to_dict())

    res.to_csv(a.report, index=False)       # antes do UPDATE
    log.info("Relatório gravado em %s", a.report)

    if a.modo != "executar":
        log.info("MODO RELATORIO: nada foi gravado no banco. Para aplicar use --modo executar")
        return

    with engine.begin() as conn:            # uma transação
        n = bulk_update(conn, a.table, res, f"{a.table}_brkm_tmp")
    log.info("UPDATE aplicado em %d linhas (apenas br/km vazios).", n)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--db-url", default=os.environ.get("DB_URL"),
                    help="URL SQLAlchemy (ou variável de ambiente DB_URL)")
    ap.add_argument("--table", default="prf_staging")
    ap.add_argument("--geojson", default=DEFAULT_GEOJSON, help="SNV (rodovias_Geo.json)")
    ap.add_argument("--municipios", required=True, help="Malha municipal do IBGE")
    ap.add_argument("--col-mun-nome", default=None, help="Coluna do nome do município na malha")
    ap.add_argument("--col-mun-uf", default=None, help="Coluna da sigla da UF na malha")
    ap.add_argument("--ufs", default=TODAS, help="UFs processadas (padrão: todas)")
    ap.add_argument("--tipos", default="B", help="Sigla_Tipo_Trecho aceitas (B = Eixo Principal) ou ALL")
    ap.add_argument("--modo", choices=["relatorio", "executar"], default="relatorio")
    ap.add_argument("--report", default="relatorio_br_km.csv")
    ap.add_argument("--max-dist", type=float, default=300.0,
                    help="Distância máxima (m) da coordenada ao eixo da rodovia (padrão 300)")
    ap.add_argument("--ambig-margin", type=float, default=50.0,
                    help="Diferença mínima (m) entre a 1a e 2a BR candidatas (padrão 50)")
    ap.add_argument("--km-tol", type=float, default=0.5,
                    help="Tolerância (km) ao exigir que o trecho cubra o km informado (padrão 0.5)")
    ap.add_argument("--fuzzy", type=float, default=0.90,
                    help="Similaridade mínima entre nomes de município, 0-1 (padrão 0.90)")
    ap.add_argument("--diag-dist", type=float, default=3000.0,
                    help="Raio (m) do diagnóstico da rodovia mais próxima p/ LONGE_DO_EIXO; 0 desativa (padrão 3000)")
    ap.add_argument("--vote-radius", type=float, default=150.0,
                    help="Raio (m) de busca de acidentes já preenchidos p/ desempate (padrão 150)")
    ap.add_argument("--vote-min", type=int, default=3,
                    help="Mínimo de acidentes vizinhos para desempatar; 0 desativa (padrão 3)")
    ap.add_argument("--vote-share", type=float, default=0.8,
                    help="Fração mínima de votos da BR vencedora, 0-1 (padrão 0.8)")
    ap.add_argument("--mun-tol-m", type=float, default=300.0,
                    help="Tolerância (m) para coordenada na divisa de municípios (padrão 300)")
    a = ap.parse_args()
    a.ufs_set = {u.strip().upper() for u in a.ufs.split(",") if u.strip()}

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not a.db_url:
        log.error("Informe --db-url ou a variável DB_URL")
        return 2
    if not IDENT_RE.match(a.table):
        log.error("Nome de tabela inválido: %s", a.table)
        return 2

    run(create_engine(a.db_url, pool_pre_ping=True), a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
