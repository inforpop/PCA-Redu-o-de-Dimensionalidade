"""Carregamento de dados: conjuntos de exemplo do scikit-learn ou CSV enviado pelo usuário."""
import io

import numpy as np
import pandas as pd
from sklearn import datasets

CONJUNTOS = {
    "iris": ("Iris — 150 flores, 4 atributos", datasets.load_iris),
    "wine": ("Vinhos — 178 amostras, 13 atributos", datasets.load_wine),
    "cancer": ("Câncer de mama — 569 amostras, 30 atributos", datasets.load_breast_cancer),
    "digits": ("Dígitos manuscritos 8x8 — 1797 amostras, 64 atributos", datasets.load_digits),
}

MAX_LINHAS_CSV = 5000
MAX_COLUNAS_CSV = 64


def listar_conjuntos():
    return [{"id": k, "nome": v[0]} for k, v in CONJUNTOS.items()]


def carregar_conjunto(nome):
    if nome not in CONJUNTOS:
        raise ValueError(f"Conjunto desconhecido: {nome}")
    bunch = CONJUNTOS[nome][1]()
    X = np.asarray(bunch.data, dtype=float)
    y = np.asarray(bunch.target)
    atributos = [str(f) for f in getattr(bunch, "feature_names", [f"x{i}" for i in range(X.shape[1])])]
    nomes_classes = [str(t) for t in bunch.target_names]
    rotulos = [nomes_classes[i] for i in y]
    return X, rotulos, atributos, CONJUNTOS[nome][0]


def carregar_csv(arquivo_bytes, coluna_rotulo=None):
    """Lê um CSV (vírgula ou ponto e vírgula). Usa só colunas numéricas; a coluna de rótulo é opcional."""
    texto = arquivo_bytes.decode("utf-8-sig", errors="replace")
    df = pd.read_csv(io.StringIO(texto), sep=None, engine="python")
    if len(df) > MAX_LINHAS_CSV:
        df = df.sample(MAX_LINHAS_CSV, random_state=42)

    rotulos = None
    if coluna_rotulo and coluna_rotulo in df.columns:
        rotulos = df[coluna_rotulo].astype(str).tolist()
        df = df.drop(columns=[coluna_rotulo])
    else:
        # usa automaticamente a última coluna não numérica como rótulo, se houver
        nao_numericas = df.select_dtypes(exclude="number").columns
        if len(nao_numericas):
            rotulos = df[nao_numericas[-1]].astype(str).tolist()

    num = df.select_dtypes(include="number")
    if num.shape[1] < 2:
        raise ValueError("O CSV precisa de pelo menos 2 colunas numéricas.")
    if num.shape[1] > MAX_COLUNAS_CSV:
        num = num.iloc[:, :MAX_COLUNAS_CSV]
    mascara = num.notna().all(axis=1).to_numpy()
    X = num.to_numpy(dtype=float)[mascara]
    if rotulos is None:
        rotulos = ["amostra"] * len(X)
    else:
        rotulos = [r for r, m in zip(rotulos, mascara) if m]
    if len(X) < 3:
        raise ValueError("O CSV precisa de pelo menos 3 linhas completas.")
    return X, rotulos, [str(c) for c in num.columns], "CSV enviado"
