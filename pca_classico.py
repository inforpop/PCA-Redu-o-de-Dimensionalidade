"""PCA clássico com scikit-learn."""
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

MAX_PONTOS_GRAFICO = 2000


def preparar(X, padronizar=True):
    if padronizar:
        return StandardScaler().fit_transform(X)
    return X - X.mean(axis=0)


def executar(X, rotulos, atributos, n_componentes=2, padronizar=True):
    n, d = X.shape
    Xs = preparar(X, padronizar)
    k_max = min(n, d)
    n_componentes = int(max(1, min(n_componentes, k_max)))

    completo = PCA(n_components=k_max).fit(Xs)
    var = completo.explained_variance_ratio_
    acum = np.cumsum(var)
    comp_95 = int(np.searchsorted(acum, 0.95) + 1)

    pca = PCA(n_components=n_componentes).fit(Xs)
    Z = pca.transform(Xs)

    # erro de reconstrução (MSE) para k = 1..min(k_max, 30)
    erros = []
    for k in range(1, min(k_max, 30) + 1):
        comps = completo.components_[:k]
        rec = (Xs @ comps.T) @ comps
        erros.append(float(np.mean((Xs - rec) ** 2)))

    # pontos para gráfico (amostra se houver muitos)
    idx = np.arange(n)
    if n > MAX_PONTOS_GRAFICO:
        idx = np.random.default_rng(0).choice(n, MAX_PONTOS_GRAFICO, replace=False)
    Z3 = completo.transform(Xs)[:, :3]

    cargas = pca.components_  # (n_componentes, d)
    top = []
    for i, c in enumerate(cargas[: min(3, n_componentes)]):
        ordem = np.argsort(-np.abs(c))[:5]
        top.append({
            "componente": f"PC{i + 1}",
            "atributos": [{"nome": atributos[j], "carga": round(float(c[j]), 4)} for j in ordem],
        })

    return {
        "n_amostras": n,
        "n_atributos": d,
        "n_componentes": n_componentes,
        "variancia_explicada": [float(v) for v in var[:30]],
        "variancia_acumulada": [float(v) for v in acum[:30]],
        "variancia_retida": float(acum[n_componentes - 1]),
        "componentes_95": comp_95,
        "compressao": round(d / n_componentes, 2),
        "erro_reconstrucao": erros,
        "atributos": atributos,
        "cargas": [[float(v) for v in linha] for linha in cargas[: min(n_componentes, 10)]],
        "principais_atributos": top,
        "projecao": {
            "pc1": [float(v) for v in Z3[idx, 0]],
            "pc2": [float(v) for v in Z3[idx, 1]] if Z3.shape[1] > 1 else [0.0] * len(idx),
            "pc3": [float(v) for v in Z3[idx, 2]] if Z3.shape[1] > 2 else [0.0] * len(idx),
            "rotulos": [rotulos[i] for i in idx],
        },
        "biplot": [
            {"nome": atributos[j], "x": float(completo.components_[0, j]),
             "y": float(completo.components_[1, j]) if k_max > 1 else 0.0}
            for j in range(d)
        ][:20],
        "autovalores": [float(v) for v in completo.explained_variance_[:30]],
        "_autovetores": completo.components_,  # uso interno (comparação com o quântico)
        "_Z": Z,
    }
