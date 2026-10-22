#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
analisar_acidentes_prf.py

ETL e validação geoespacial dos dados de acidentes da PRF: extrai os
.zip anuais, consolida os CSVs, valida latitude/longitude e testa a
plausibilidade geodésica das coordenadas no recorte Nordeste.

Uso:
    python analisar_acidentes_prf.py --input-dir PASTA_ZIPS --extract-dir PASTA_SAIDA
"""

from __future__ import annotations

import argparse
import re
import warnings
import zipfile
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=FutureWarning)

NORDESTE_UFS = ["BA", "PE", "CE", "MA", "PB", "PI", "RN", "AL", "SE"]

BRASIL_BBOX = {"lat_min": -33.75, "lat_max": 5.27, "lon_min": -73.99, "lon_max": -28.85}

UF_BBOX_NORDESTE = {
    "BA": {"lat_min": -18.35, "lat_max": -8.53, "lon_min": -46.62, "lon_max": -37.35},
    "PE": {"lat_min": -9.50, "lat_max": -7.28, "lon_min": -41.40, "lon_max": -34.75},
    "CE": {"lat_min": -7.87, "lat_max": -2.78, "lon_min": -41.42, "lon_max": -37.20},
    "MA": {"lat_min": -10.26, "lat_max": -1.00, "lon_min": -48.85, "lon_max": -41.75},
    "PB": {"lat_min": -8.30, "lat_max": -6.00, "lon_min": -38.80, "lon_max": -34.75},
    "PI": {"lat_min": -10.95, "lat_max": -2.74, "lon_min": -45.99, "lon_max": -40.35},
    "RN": {"lat_min": -6.98, "lat_max": -4.80, "lon_min": -38.60, "lon_max": -34.95},
    "AL": {"lat_min": -10.50, "lat_max": -8.81, "lon_min": -38.25, "lon_max": -35.13},
    "SE": {"lat_min": -11.57, "lat_max": -9.51, "lon_min": -38.25, "lon_max": -36.35},
}

COLUMN_ALIASES = {
    "id": ["id", "num_acidente", "id_acidente"],
    "uf": ["uf"],
    "br": ["br"],
    "km": ["km"],
    "latitude": ["latitude", "lat"],
    "longitude": ["longitude", "lon", "long"],
}

REQUIRED_FOR_GEO = ["id", "uf", "br", "km", "latitude", "longitude"]
YEAR_RE = re.compile(r"(19|20)\d{2}")


# ---------- Etapa 1: descompactação ----------

def extract_zips(input_dir: Path, extract_dir: Path) -> dict:
    """Descompacta os .zip de input_dir, identifica o ano de cada um e
    extrai o CSV principal como acidentes_<ano>.csv em extract_dir.
    Retorna um dict {ano: caminho_do_csv}."""
    extract_dir.mkdir(parents=True, exist_ok=True)
    zip_paths = sorted(input_dir.glob("*.zip"))
    if not zip_paths:
        raise FileNotFoundError(f"Nenhum .zip encontrado em {input_dir}")

    resultado = {}
    print(f"[1/6] {len(zip_paths)} arquivo(s) .zip em {input_dir}")

    for zip_path in zip_paths:
        with zipfile.ZipFile(zip_path) as zf:
            csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not csvs:
                warnings.warn(f"  {zip_path.name}: sem CSV, pulando.")
                continue

            escolhido = csvs[0] if len(csvs) == 1 else max(csvs, key=lambda n: zf.getinfo(n).file_size)
            m = YEAR_RE.search(zip_path.stem) or YEAR_RE.search(Path(escolhido).stem)
            if not m:
                warnings.warn(f"  {zip_path.name}: ano não identificado, pulando.")
                continue

            ano = int(m.group(0))
            destino = extract_dir / f"acidentes_{ano}.csv"
            if not destino.exists():
                with zf.open(escolhido) as src, open(destino, "wb") as dst:
                    dst.write(src.read())

            resultado[ano] = destino
            print(f"  {zip_path.name} -> {destino.name} (ano {ano})")

    if not resultado:
        raise RuntimeError("Nenhum CSV pôde ser extraído.")
    return dict(sorted(resultado.items()))


# ---------- Etapa 2: leitura ----------

def _build_rename_map(cols: list) -> dict:
    """Mapeia os nomes de coluna originais (case-insensitive) para os
    nomes canônicos definidos em COLUMN_ALIASES."""
    norm = {c: c.strip().lower() for c in cols}
    rename = {}
    for canon, aliases in COLUMN_ALIASES.items():
        for orig, n in norm.items():
            if n in aliases:
                rename[orig] = canon
                break
    return rename


def _parse_decimal(series: pd.Series) -> pd.Series:
    """Converte uma coluna de texto para float, tratando tanto vírgula
    (formato BR) quanto ponto (usado por alguns anos) como separador
    decimal. Só remove ponto como separador de milhar quando há vírgula
    na mesma string, evitando corromper valores que já vêm com ponto
    decimal."""

    def fix(s):
        s = str(s).strip()
        if "," in s:
            s = s.replace(".", "").replace(",", ".")
        return s

    return pd.to_numeric(series.map(fix), errors="coerce")


def load_and_concat(csv_por_ano: dict) -> pd.DataFrame:
    """Lê cada CSV do dict {ano: caminho}, normaliza colunas e tipos, e
    concatena tudo num único DataFrame no nível de pessoa envolvida."""
    print(f"\n[2/6] Lendo {len(csv_por_ano)} arquivo(s)...")
    dfs = []

    for ano, caminho in csv_por_ano.items():
        df = pd.read_csv(caminho, sep=";", encoding="latin-1", dtype=str, low_memory=False)
        df = df.rename(columns=_build_rename_map(list(df.columns)))

        faltantes = [c for c in REQUIRED_FOR_GEO if c not in df.columns]
        if faltantes:
            warnings.warn(f"  acidentes_{ano}.csv: colunas ausentes {faltantes}")

        for col in ("latitude", "longitude", "km"):
            df[col] = _parse_decimal(df[col]) if col in df.columns else np.nan

        df["uf"] = df["uf"].astype(str).str.strip().str.upper() if "uf" in df.columns else None
        df["br"] = df["br"].astype(str).str.strip() if "br" in df.columns else None
        if "id" not in df.columns:
            df["id"] = np.arange(len(df))

        df["ano"] = ano
        dfs.append(df)
        print(f"  acidentes_{ano}.csv: {len(df):,} linhas".replace(",", "."))

    full = pd.concat(dfs, ignore_index=True, sort=False)
    print(f"  Total: {len(full):,} linhas (nível pessoa).".replace(",", "."))
    return full


def dedupe_por_acidente(df: pd.DataFrame) -> pd.DataFrame:
    """Reduz de 1 linha por pessoa para 1 linha por acidente, usando a
    chave (ano, id) — o id pode se repetir entre anos diferentes."""
    return df.drop_duplicates(subset=["ano", "id"], keep="first").copy()


# ---------- Etapa 3: validação geral ----------

def validar_coordenadas(df: pd.DataFrame) -> dict:
    """Calcula indicadores de qualidade de latitude/longitude sobre todo
    o dataset: % ausente, zerada, fora do Brasil, válida e duplicada
    entre acidentes distintos. Retorna um dict com os resultados."""
    print("\n[3/6] Validando coordenadas...")
    n = len(df)
    lat, lon = df["latitude"], df["longitude"]

    ausente = lat.isna() | lon.isna()
    zerada = (~ausente) & (lat.round(6) == 0) & (lon.round(6) == 0)
    fora = (~ausente) & ~zerada & (
        (lat < BRASIL_BBOX["lat_min"]) | (lat > BRASIL_BBOX["lat_max"]) |
        (lon < BRASIL_BBOX["lon_min"]) | (lon > BRASIL_BBOX["lon_max"])
    )
    validas = ~ausente & ~zerada & ~fora
    dup = df.loc[validas, ["latitude", "longitude"]].round(6).duplicated(keep=False)

    r = {
        "n": n,
        "pct_ausente": round(100 * ausente.mean(), 2),
        "pct_zerada": round(100 * zerada.mean(), 2),
        "pct_fora_bbox": round(100 * fora.mean(), 2),
        "pct_valida": round(100 * validas.mean(), 2),
        "pct_duplicada": round(100 * dup.sum() / n, 2) if n else np.nan,
    }
    print(f"  N: {n:,} | válida: {r['pct_valida']}% | duplicada: {r['pct_duplicada']}%".replace(",", "."))
    return r


def validar_nordeste(df: pd.DataFrame) -> pd.DataFrame:
    """Repete a validação de coordenadas isolando cada um dos 9 estados
    do Nordeste, e checa se a coordenada cai dentro do bounding box
    aproximado da própria UF declarada. Retorna um DataFrame resumo."""
    print("\n[4/6] Validando os 9 estados do Nordeste...")
    df_ne = df[df["uf"].isin(NORDESTE_UFS)]
    linhas = []

    for uf in NORDESTE_UFS:
        sub = df_ne[df_ne["uf"] == uf]
        n = len(sub)
        if n == 0:
            linhas.append({"uf": uf, "n_acidentes": 0, "pct_valida": np.nan, "pct_bbox_ok": np.nan})
            continue

        lat, lon = sub["latitude"], sub["longitude"]
        ausente = lat.isna() | lon.isna()
        zerada = (~ausente) & (lat.round(6) == 0) & (lon.round(6) == 0)
        fora = (~ausente) & ~zerada & (
            (lat < BRASIL_BBOX["lat_min"]) | (lat > BRASIL_BBOX["lat_max"]) |
            (lon < BRASIL_BBOX["lon_min"]) | (lon > BRASIL_BBOX["lon_max"])
        )
        valida = ~ausente & ~zerada & ~fora

        bbox = UF_BBOX_NORDESTE[uf]
        dentro = valida & lat.between(bbox["lat_min"], bbox["lat_max"]) & lon.between(bbox["lon_min"], bbox["lon_max"])
        pct_bbox = 100 * dentro.sum() / valida.sum() if valida.sum() else np.nan

        linhas.append({
            "uf": uf,
            "n_acidentes": n,
            "pct_valida": round(100 * valida.mean(), 2),
            "pct_bbox_ok": round(pct_bbox, 2) if pct_bbox == pct_bbox else np.nan,
        })

    resumo = pd.DataFrame(linhas).sort_values("n_acidentes", ascending=False)
    print(resumo.to_string(index=False))
    return resumo


def separar_por_confianca(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa os acidentes com coordenada válida em dois grupos: alta
    confiança (coordenada não repetida em nenhum outro acidente) e
    baixa confiança (coordenada repetida em 1+ outros acidentes)."""
    print("\n[5/6] Separando por confiança de coordenada...")
    lat, lon = df["latitude"], df["longitude"]

    ausente = lat.isna() | lon.isna()
    zerada = (~ausente) & (lat.round(6) == 0) & (lon.round(6) == 0)
    fora = (~ausente) & ~zerada & (
        (lat < BRASIL_BBOX["lat_min"]) | (lat > BRASIL_BBOX["lat_max"]) |
        (lon < BRASIL_BBOX["lon_min"]) | (lon > BRASIL_BBOX["lon_max"])
    )
    validas = df.loc[~ausente & ~zerada & ~fora].copy()
    dup = validas[["latitude", "longitude"]].round(6).duplicated(subset=["latitude", "longitude"], keep=False)
    alta, baixa = validas.loc[~dup.values], validas.loc[dup.values]

    print(f"  Alta confiança: {len(alta):,} | Baixa confiança: {len(baixa):,}".replace(",", "."))
    return alta, baixa


# ---------- Etapa 6: plausibilidade geodésica ----------

def haversine_km(lat1, lon1, lat2, lon2) -> np.ndarray:
    """Distância geodésica (fórmula de haversine) em km entre pares de
    coordenadas, vetorizada com numpy."""
    R = 6371.0088
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return R * 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def _spearman(x: np.ndarray, y: np.ndarray) -> Optional[float]:
    """Correlação de Spearman entre dois arrays (via ranks). Retorna
    None se não houver variância suficiente para calcular."""
    if len(x) < 2:
        return None
    rx, ry = pd.Series(x).rank(), pd.Series(y).rank()
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(rx.corr(ry))


def testar_plausibilidade(
    df: pd.DataFrame, janela_km=50.0, min_pontos=15, max_amostra=150, seed=42
) -> Optional[float]:
    """Testa se a coordenada é geograficamente plausível: para cada par
    de acidentes dentro de uma mesma janela de KM por (BR, UF), calcula
    a correlação de Spearman entre a diferença de KM declarado e a
    distância geodésica real. Retorna a correlação média, ponderada
    pelo número de pares de cada janela."""
    rng = np.random.default_rng(seed)
    base = df.dropna(subset=["latitude", "longitude", "km", "uf", "br"])
    base = base[(base["latitude"] != 0) | (base["longitude"] != 0)]

    corrs, pesos = [], []
    for (_, _), grupo in base.groupby(["br", "uf"]):
        if len(grupo) < min_pontos:
            continue

        grupo = grupo.copy()
        grupo["janela"] = (grupo["km"] // janela_km) * janela_km

        for _, sub in grupo.groupby("janela"):
            n = len(sub)
            if n < min_pontos:
                continue
            if n > max_amostra:
                sub = sub.iloc[rng.choice(n, size=max_amostra, replace=False)]
                n = max_amostra

            lat, lon, km = sub["latitude"].to_numpy(), sub["longitude"].to_numpy(), sub["km"].to_numpy()
            i, j = np.triu_indices(n, k=1)
            delta_km = np.abs(km[i] - km[j])
            dist = haversine_km(lat[i], lon[i], lat[j], lon[j])

            ok = ~((delta_km == 0) & (dist == 0))
            if ok.sum() < min_pontos:
                continue

            corr = _spearman(delta_km[ok], dist[ok])
            if corr is not None:
                corrs.append(corr)
                pesos.append(int(ok.sum()))

    if not corrs:
        print("  Nenhuma janela com pontos suficientes.")
        return None

    corr_ponderada = float(np.average(corrs, weights=pesos))
    print(f"  Janelas: {len(corrs)} | Pares: {sum(pesos):,} | Spearman ponderado: {corr_ponderada:.3f}".replace(",", "."))
    return corr_ponderada


# ---------- Main ----------

def main():
    """Orquestra o pipeline completo: extração, leitura, validação de
    coordenadas (geral e Nordeste), separação por confiança e teste de
    plausibilidade geodésica. Salva o resumo em CSV."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", type=Path, required=True)
    ap.add_argument("--extract-dir", type=Path, required=True)
    ap.add_argument("--janela-km", type=float, default=50.0)
    ap.add_argument("--min-pontos", type=int, default=15)
    args = ap.parse_args()

    csv_por_ano = extract_zips(args.input_dir, args.extract_dir)
    df = load_and_concat(csv_por_ano)
    df_acc = dedupe_por_acidente(df)

    geral = validar_coordenadas(df_acc)
    resumo_ne = validar_nordeste(df_acc)

    df_ne = df_acc[df_acc["uf"].isin(NORDESTE_UFS)]
    alta, baixa = separar_por_confianca(df_ne)

    print(f"\n[6/6] Testando plausibilidade geodésica (janelas de {args.janela_km:.0f}km)...")
    print("  === Alta confiança ===")
    corr_alta = testar_plausibilidade(alta, args.janela_km, args.min_pontos)
    print("  === Baixa confiança ===")
    corr_baixa = testar_plausibilidade(baixa, args.janela_km, args.min_pontos)

    resultado = pd.DataFrame([
        {"grupo": "geral_brasil", "n_acidentes": geral["n"], "pct_valida": geral["pct_valida"],
         "pct_duplicada": geral["pct_duplicada"], "spearman": None},
        {"grupo": "nordeste_alta_confianca", "n_acidentes": len(alta), "pct_valida": None,
         "pct_duplicada": None, "spearman": round(corr_alta, 3) if corr_alta is not None else None},
        {"grupo": "nordeste_baixa_confianca", "n_acidentes": len(baixa), "pct_valida": None,
         "pct_duplicada": None, "spearman": round(corr_baixa, 3) if corr_baixa is not None else None},
    ])
    print("\n" + resultado.to_string(index=False))

    saida = args.extract_dir / "resumo_validacao.csv"
    resultado.to_csv(saida, index=False)
    resumo_ne.to_csv(args.extract_dir / "resumo_nordeste.csv", index=False)
    print(f"\nSalvo em: {saida}")


if __name__ == "__main__":
    main()