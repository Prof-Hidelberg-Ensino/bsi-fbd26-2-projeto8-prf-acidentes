#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Geocodificação da staging da PRF por REFERENCIAMENTO LINEAR no SNV (DNIT).

A latitude/longitude atual da tabela NÃO é usada para calcular a nova posição.
A posição sai somente de (uf, br, km):

    1. Acha o trecho do SNV com mesma uf/br cujo intervalo
       [Quilometragem_Inicio, Quilometragem_Fim] contém o km.
    2. fração = (km - km_ini) / (km_fim - km_ini)
    3. ponto  = ponto da linha do trecho a essa fração do comprimento.

Premissa: a geometria de cada trecho do SNV está orientada do km inicial para
o km final (padrão do SNV).

NÃO ALTERA A ESTRUTURA DA TABELA:
    - nenhum ALTER TABLE, nenhuma coluna nova, nenhuma mudança de chave;
    - o único comando que toca a tabela é UPDATE de `latitude` e `longitude`
      (via join pelo `id`) nas linhas em que foi possível calcular a posição;
    - a tabela auxiliar do lote é TEMPORARY (some ao fim da transação);
    - status, desvio e coordenadas antigas/novas vão para um CSV de relatório
      (--report), que serve de auditoria e de backup para reverter.

Status (no relatório):
    OK_KM              km dentro de um trecho do SNV
    OK_KM_TOLERANCIA   km fora do trecho por até --km-tol; usado o extremo mais próximo
    KM_FORA_DO_TRECHO  nenhum trecho cobre o km (nem dentro da tolerância)
    SEM_TRECHO_UF_BR   (uf, br) não existe no SNV filtrado
    KM_INVALIDO        km/br nulo ou inválido
Só os status OK_* alteram latitude/longitude.

Dependências:
    pip install geopandas shapely pandas numpy sqlalchemy pyogrio psycopg2-binary

Uso:
    export DB_URL="postgresql+psycopg2://user:senha@localhost:5432/prf"
    python snap_snv_staging.py --table prf_staging
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import time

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

OK_STATUSES = ("OK_KM", "OK_KM_TOLERANCIA")
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

log = logging.getLogger("snap_snv")


# --------------------------------------------------------------------------- #
# SNV
# --------------------------------------------------------------------------- #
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


def load_snv(path: str, tipos: set[str] | None) -> pd.DataFrame:
    """Carrega o SNV e devolve DataFrame de trechos com a linha (em metros) de cada um."""
    t0 = time.time()
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs(CRS_GEO)  # GeoJSON sem CRS declarado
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
    segs = pd.DataFrame({
        "seg_id": gdf["id_snv"].astype("int64").to_numpy(),
        "uf": gdf["Unidade_Federacao"].astype(str).str.strip().str.upper().to_numpy(),
        "br": pd.to_numeric(gdf["Codigo_BR"], errors="coerce").to_numpy(),
        "km_ini": np.minimum(k1, k2).to_numpy(),
        "km_fim": np.maximum(k1, k2).to_numpy(),
        "line": [_single_line(g) for g in gdf.geometry],
    })
    segs = segs.dropna(subset=["br", "km_ini", "km_fim", "line"])
    segs["br"] = segs["br"].astype(int)
    segs = segs.sort_values("km_ini", kind="mergesort").reset_index(drop=True)
    segs["seg_idx"] = np.arange(len(segs))
    log.info("SNV: %d trechos, %d pares (uf, br), carregados em %.1fs",
             len(segs), segs[["uf", "br"]].drop_duplicates().shape[0], time.time() - t0)
    return segs


# --------------------------------------------------------------------------- #
# Referenciamento linear
# --------------------------------------------------------------------------- #
def locate(triples: pd.DataFrame, segs: pd.DataFrame, km_tol: float) -> pd.DataFrame:
    """
    triples: colunas uf (str), br (int), km (float), únicas.
    Retorna o mesmo índice com: status, seg_id, lat_new, lon_new, x_m, y_m.
    """
    out = pd.DataFrame(index=triples.index)
    out["status"] = "KM_FORA_DO_TRECHO"
    for c in ("seg_id", "x_m", "y_m", "lat_new", "lon_new"):
        out[c] = np.nan
    if len(triples) == 0:
        return out

    left = triples[["uf", "br", "km"]].sort_values("km", kind="mergesort")
    right = segs[["uf", "br", "km_ini", "km_fim", "seg_idx"]]

    # Trecho com maior km_ini <= km (candidato "dentro") e menor km_ini >= km (candidato "adiante")
    b = pd.merge_asof(left, right, left_on="km", right_on="km_ini",
                      by=["uf", "br"], direction="backward")
    f = pd.merge_asof(left, right, left_on="km", right_on="km_ini",
                      by=["uf", "br"], direction="forward")
    b.index = left.index
    f.index = left.index

    km = left["km"].to_numpy()
    inside_b = (b["km_fim"].notna() & (b["km"] <= b["km_fim"])).to_numpy()
    near_b = (b["km_fim"].notna() & ~(b["km"] <= b["km_fim"])
              & ((b["km"] - b["km_fim"]) <= km_tol)).to_numpy()
    near_f = (f["km_ini"].notna() & ((f["km_ini"] - f["km"]) <= km_tol)).to_numpy()

    seg_idx = np.select(
        [inside_b, near_b, near_f],
        [b["seg_idx"].fillna(-1), b["seg_idx"].fillna(-1), f["seg_idx"].fillna(-1)],
        default=-1,
    ).astype(np.int64)
    found = seg_idx >= 0

    status = np.select([inside_b, near_b | near_f], ["OK_KM", "OK_KM_TOLERANCIA"],
                       default="KM_FORA_DO_TRECHO")
    keys = set(zip(segs["uf"], segs["br"]))
    no_key = np.array([(u, int(r)) not in keys for u, r in zip(left["uf"], left["br"])])
    status = np.where(no_key, "SEM_TRECHO_UF_BR", status)

    res = pd.DataFrame({"status": status}, index=left.index)
    for c in ("seg_id", "x_m", "y_m", "lat_new", "lon_new"):
        res[c] = np.nan

    ok = found & ~no_key
    if ok.any():
        s = segs.set_index("seg_idx")
        idx = seg_idx[ok]
        k_ini = s["km_ini"].to_numpy()[idx]
        k_fim = s["km_fim"].to_numpy()[idx]
        width = k_fim - k_ini
        frac = np.where(width > 0, (km[ok] - k_ini) / np.where(width > 0, width, 1.0), 0.0)
        frac = np.clip(frac, 0.0, 1.0)
        lines = np.array(s["line"].to_numpy(), dtype=object)[idx]
        pts = shapely.line_interpolate_point(lines, frac, normalized=True)
        res.loc[ok, "seg_id"] = s["seg_id"].to_numpy()[idx]
        res.loc[ok, "x_m"] = shapely.get_x(pts)
        res.loc[ok, "y_m"] = shapely.get_y(pts)
    res.loc[~ok & ~no_key, "status"] = "KM_FORA_DO_TRECHO"

    # metros -> graus (EPSG:4674)
    m = res["x_m"].notna()
    if m.any():
        back = gpd.GeoSeries(gpd.points_from_xy(res.loc[m, "x_m"], res.loc[m, "y_m"]),
                             index=res.index[m], crs=CRS_METRIC).to_crs(CRS_GEO)
        res.loc[m, "lon_new"] = back.x.round(8)
        res.loc[m, "lat_new"] = back.y.round(8)

    return res.reindex(triples.index)


def process_uf(df: pd.DataFrame, segs: pd.DataFrame, km_tol: float) -> pd.DataFrame:
    """Calcula as novas coordenadas de um lote (uma UF) usando apenas uf, br, km."""
    d = pd.DataFrame({"id": df["id"].to_numpy()})
    d["uf"] = df["uf"].astype(str).str.strip().str.upper().to_numpy()
    d["br"] = pd.to_numeric(df["br"], errors="coerce").to_numpy()
    d["km"] = pd.to_numeric(df["km"].astype(str).str.replace(",", ".", regex=False),
                            errors="coerce").to_numpy()
    # Coordenada atual: só para o relatório e para medir o desvio
    for col, name in (("latitude", "lat_orig"), ("longitude", "lon_orig")):
        d[name] = pd.to_numeric(df[col].astype(str).str.replace(",", ".", regex=False),
                                errors="coerce").to_numpy()

    valid = d["br"].notna() & d["km"].notna() & (d["km"] >= 0)
    d["status"] = "KM_INVALIDO"
    for c in ("id_snv", "lat_new", "lon_new", "dist_m", "x_m", "y_m"):
        d[c] = np.nan

    v = d.loc[valid, ["uf", "br", "km"]].copy()
    v["br"] = v["br"].astype(int)
    triples = v.drop_duplicates().reset_index(drop=True)
    triples = pd.concat([triples, locate(triples, segs, km_tol)], axis=1)

    merged = v.reset_index().merge(triples, on=["uf", "br", "km"], how="left").set_index("index")
    d.loc[merged.index, "status"] = merged["status"].to_numpy()
    d.loc[merged.index, "id_snv"] = merged["seg_id"].to_numpy()
    for c in ("lat_new", "lon_new", "x_m", "y_m"):
        d.loc[merged.index, c] = merged[c].to_numpy()

    # Desvio (m) entre a coordenada antiga e a nova — informativo
    m = (d["x_m"].notna() & d["lat_orig"].between(LAT_MIN, LAT_MAX)
         & d["lon_orig"].between(LON_MIN, LON_MAX))
    if m.any():
        old = gpd.GeoSeries(gpd.points_from_xy(d.loc[m, "lon_orig"], d.loc[m, "lat_orig"]),
                            index=d.index[m], crs=CRS_GEO).to_crs(CRS_METRIC)
        d.loc[m, "dist_m"] = np.hypot(old.x.to_numpy() - d.loc[m, "x_m"].to_numpy(),
                                      old.y.to_numpy() - d.loc[m, "y_m"].to_numpy()).round(1)

    return d[["id", "uf", "br", "km", "lat_orig", "lon_orig",
              "lat_new", "lon_new", "dist_m", "status", "id_snv"]]


# --------------------------------------------------------------------------- #
# Banco de dados (somente UPDATE de latitude/longitude)
# --------------------------------------------------------------------------- #
def bulk_update(conn: Connection, table: str, res: pd.DataFrame, tmp: str) -> int:
    """
    Carrega (id, lat_new, lon_new) numa tabela TEMPORARY e faz UM UPDATE por join
    na PK. Nenhuma alteração estrutural na tabela original.
    """
    upd = res.loc[res["status"].isin(OK_STATUSES), ["id", "lat_new", "lon_new"]]
    if upd.empty:
        return 0

    conn.execute(text(f"DROP TABLE IF EXISTS {tmp}"))
    conn.execute(text(
        f"CREATE TEMPORARY TABLE {tmp} (id BIGINT, lat_new DOUBLE PRECISION, lon_new DOUBLE PRECISION)"))
    upd.to_sql(tmp, conn, if_exists="append", index=False, method="multi", chunksize=4000)
    conn.execute(text(f"CREATE INDEX idx_{tmp}_id ON {tmp} (id)"))

    dialect = conn.dialect.name
    if dialect == "postgresql":
        sql = f"""UPDATE {table} AS t
                  SET latitude = s.lat_new, longitude = s.lon_new
                  FROM {tmp} AS s WHERE t.id = s.id"""
    elif dialect in ("mysql", "mariadb"):
        sql = f"""UPDATE {table} t JOIN {tmp} s ON t.id = s.id
                  SET t.latitude = s.lat_new, t.longitude = s.lon_new"""
    else:  # SQLite / genérico
        sql = f"""UPDATE {table} SET
                    latitude  = (SELECT lat_new FROM {tmp} s WHERE s.id = {table}.id),
                    longitude = (SELECT lon_new FROM {tmp} s WHERE s.id = {table}.id)
                  WHERE id IN (SELECT id FROM {tmp})"""
    conn.execute(text(sql))
    conn.execute(text(f"DROP TABLE {tmp}"))
    return len(upd)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def run(engine: Engine, table: str, geojson: str, tipos: set[str] | None,
        km_tol: float, report: str | None, dry_run: bool) -> None:
    segs = load_snv(geojson, tipos)
    tmp = f"{table}_snap_tmp"

    with engine.connect() as conn:
        ufs = [r[0] for r in conn.execute(text(
            f"SELECT DISTINCT uf FROM {table} WHERE uf IS NOT NULL"))]
    log.info("UFs a processar: %s%s", ufs, "  [DRY-RUN: nada será gravado]" if dry_run else "")

    if report and os.path.exists(report):
        os.remove(report)

    total, t_all, first = 0, time.time(), True
    for uf in ufs:
        t0 = time.time()
        with engine.connect() as conn:
            df = pd.read_sql(text(
                f"SELECT id, uf, br, km, latitude, longitude FROM {table} WHERE uf = :uf"),
                conn, params={"uf": uf})
        if df.empty:
            continue
        res = process_uf(df, segs, km_tol)

        # O relatório é gravado ANTES do UPDATE: contém as coordenadas antigas (backup)
        if report:
            res.to_csv(report, mode="a", header=first, index=False)
            first = False

        n_upd = 0
        if not dry_run:
            with engine.begin() as conn:  # 1 transação por UF
                n_upd = bulk_update(conn, table, res, tmp)

        total += len(res)
        log.info("UF %s: %d linhas, %d atualizadas, %.1fs | %s", uf, len(res), n_upd,
                 time.time() - t0, res["status"].value_counts().to_dict())
    log.info("Concluído: %d linhas em %.1f min. Relatório: %s",
             total, (time.time() - t_all) / 60, report or "(desativado)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--db-url", default=os.environ.get("DB_URL"),
                    help="URL SQLAlchemy (ou variável de ambiente DB_URL)")
    ap.add_argument("--table", default="prf_staging")
    ap.add_argument("--geojson", default=DEFAULT_GEOJSON)
    ap.add_argument("--tipos", default="B",
                    help="Siglas de Sigla_Tipo_Trecho aceitas, separadas por vírgula "
                         "(B = Eixo Principal). Use 'ALL' para todos.")
    ap.add_argument("--km-tol", type=float, default=0.5,
                    help="Tolerância (km) para km fora do intervalo do trecho (padrão 0.5)")
    ap.add_argument("--report", default="snap_report.csv",
                    help="CSV com id, coordenadas antigas/novas, desvio e status ('' desativa)")
    ap.add_argument("--dry-run", action="store_true",
                    help="Calcula e gera o relatório, mas NÃO atualiza o banco")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not args.db_url:
        log.error("Informe --db-url ou a variável DB_URL")
        return 2
    if not IDENT_RE.match(args.table):
        log.error("Nome de tabela inválido: %s", args.table)
        return 2

    tipos = None if args.tipos.upper() == "ALL" else {t.strip() for t in args.tipos.split(",")}
    engine = create_engine(args.db_url, pool_pre_ping=True)
    run(engine, args.table, args.geojson, tipos, args.km_tol, args.report or None, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
