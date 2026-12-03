"""PCA quântico (qPCA) — simulação em NumPy do algoritmo de Lloyd, Mohseni e Rebentrost (2014).

Ideia do algoritmo
------------------
1. Codificação por amplitude: cada amostra x_i vira o estado |x_i> = x_i/||x_i||.
   A mistura desses estados, pesada por ||x_i||², é a matriz densidade
       rho = Xᵀ X / tr(Xᵀ X)
   ou seja, a matriz de covariância normalizada (traço 1).
2. Exponenciação da matriz densidade: com cópias de rho aplica-se U = exp(2πi·τ·rho).
3. Estimação de fase (QPE) com t qubits de precisão: o registrador de fase mede
   k/2^t ≈ τ·λ_j com probabilidade proporcional a λ_j — os componentes de maior
   variância aparecem como os picos mais altos do histograma.
4. Após medir o pico k, o registrador de dados fica (aproximadamente) no autovetor
   u_j: tomografia desse estado devolve o componente principal.

Aqui o circuito é simulado exatamente (estado e probabilidades em NumPy) e as
medições são amostradas com um número finito de shots, então o resultado tem o
mesmo tipo de ruído estatístico que se veria em hardware ideal sem decoerência.
"""
import numpy as np

from pca_classico import preparar


def _kernel_qpe(k, fase, M):
    """|amplitude|² de medir k no QPE com M = 2^t quando a fase verdadeira é `fase`."""
    delta = fase[None, :] - (k[:, None] / M)
    s = np.sin(np.pi * delta)
    num = np.sin(np.pi * M * delta)
    with np.errstate(divide="ignore", invalid="ignore"):
        K = (num / (M * s)) ** 2
    K[np.isclose(s, 0.0)] = 1.0
    return K  # (M, n_autovalores)


def _proxima_pot2(d):
    q = int(np.ceil(np.log2(max(d, 2))))
    return q, 2 ** q


def executar(X, rotulos, atributos, n_componentes=2, padronizar=True,
             qubits_precisao=6, shots=4096, fator_escala=0.9, semente=7,
             autovetores_classicos=None):
    rng = np.random.default_rng(semente)
    n, d = X.shape
    Xs = preparar(X, padronizar)
    q_sis, D = _proxima_pot2(d)
    t = int(qubits_precisao)
    M = 2 ** t

    # 1) matriz densidade (covariância normalizada), completada com zeros até 2^q
    C = Xs.T @ Xs
    rho = np.zeros((D, D))
    rho[:d, :d] = C / np.trace(C)
    lam, U = np.linalg.eigh(rho)
    ordem = np.argsort(lam)[::-1]
    lam, U = np.clip(lam[ordem], 0, None), U[:, ordem]

    # 2) tempo de evolução: fase φ_j = τ·λ_j, com τ escolhido para φ_max < 1
    tau = fator_escala / lam[0]
    fases = tau * lam

    # 3) QPE: P(k) = Σ_j λ_j · K(k, φ_j)
    k = np.arange(M)
    K = _kernel_qpe(k, fases, M)
    P = K @ lam
    P = P / P.sum()
    contagens = rng.multinomial(shots, P)

    # picos do histograma (ignora k = 0, onde caem os autovalores ~0 e o preenchimento)
    c = contagens.astype(float).copy()
    c[0] = 0
    picos = []
    n_componentes = int(max(1, min(n_componentes, d)))
    while len(picos) < n_componentes and c.max() > 0:
        kp = int(np.argmax(c))
        picos.append(kp)
        # remove o pico inteiro: desce a encosta para os dois lados
        esq, dir_ = kp, kp
        while esq > 1 and 0 < c[esq - 1] <= c[esq]:
            esq -= 1
        while dir_ < M - 1 and 0 < c[dir_ + 1] <= c[dir_]:
            dir_ += 1
        c[esq: dir_ + 1] = 0

    # 4) estado pós-medição + tomografia com ruído de amostragem
    componentes = []
    for kp in picos:
        pesos = lam * K[kp]
        rho_k = (U * pesos) @ U.T / max(pesos.sum(), 1e-12)
        n_copias = max(int(contagens[kp]), 1)
        ruido = rng.normal(0, 1 / np.sqrt(n_copias), size=(D, D)) / D
        rho_est = rho_k + (ruido + ruido.T) / 2
        w, V = np.linalg.eigh(rho_est)
        u = V[:, -1][:d]
        u = u / np.linalg.norm(u)
        componentes.append({
            "k": kp,
            "fase": kp / M,
            "lambda_estimado": float(kp / M / tau),
            "contagens": int(contagens[kp]),
            "vetor": u,
        })
    componentes.sort(key=lambda x: -x["lambda_estimado"])

    # comparação com o PCA clássico
    Vc = autovetores_classicos if autovetores_classicos is not None else U[:d, :d].T
    tabela = []
    Wq = []
    for i, comp in enumerate(componentes):
        u = comp["vetor"]
        # componente clássico correspondente = o de maior sobreposição |<u|v_j>|²
        sobreposicoes = (Vc @ u) ** 2
        j = int(np.argmax(sobreposicoes))
        if np.dot(u, Vc[j]) < 0:
            u = -u  # o sinal de um autovetor é arbitrário
        fid = float(sobreposicoes[j])
        Wq.append(u)
        tabela.append({
            "componente": f"qPC{i + 1}",
            "pico_k": comp["k"],
            "fase": round(comp["fase"], 5),
            "contagens": comp["contagens"],
            "lambda_quantico": round(comp["lambda_estimado"], 5),
            "pc_classico": f"PC{j + 1}",
            "lambda_classico": round(float(lam[j]), 5),
            "fidelidade": round(fid, 4),
        })
    Wq = np.array(Wq)
    Z = Xs @ Wq.T

    idx = np.arange(n)
    if n > 2000:
        idx = rng.choice(n, 2000, replace=False)

    x0 = Xs[0] / (np.linalg.norm(Xs[0]) or 1.0)
    amp = np.zeros(D)
    amp[:d] = x0

    return {
        "n_amostras": n,
        "n_atributos": d,
        "qubits_sistema": q_sis,
        "qubits_precisao": t,
        "qubits_total": t + 2 * q_sis,
        "dimensao_hilbert": D,
        "shots": int(shots),
        "tau": float(tau),
        "pureza": float(np.sum(lam ** 2)),
        "entropia_von_neumann": float(-np.sum(lam[lam > 1e-12] * np.log2(lam[lam > 1e-12]))),
        "histograma": {
            "k": k.tolist(),
            "fase": (k / M).tolist(),
            "lambda": (k / M / tau).tolist(),
            "contagens": contagens.tolist(),
            "probabilidade_teorica": (P * shots).tolist(),
        },
        "autovalores_classicos": [float(v) for v in lam[: min(d, 20)]],
        "autovalores_quanticos": [r["lambda_quantico"] for r in tabela],
        "tabela": tabela,
        "variancia_retida_quantica": float(sum(r["lambda_quantico"] for r in tabela)),
        "fidelidade_media": float(np.mean([r["fidelidade"] for r in tabela if r["fidelidade"] is not None]))
        if tabela else 0.0,
        "matriz_densidade": [[round(float(v), 5) for v in linha] for linha in rho[: min(d, 32), : min(d, 32)]],
        "atributos": atributos[: min(d, 32)],
        "amplitudes_amostra0": [float(a) for a in amp],
        "projecao": {
            "pc1": [float(v) for v in Z[idx, 0]],
            "pc2": [float(v) for v in Z[idx, 1]] if Z.shape[1] > 1 else [0.0] * len(idx),
            "rotulos": [rotulos[i] for i in idx],
        },
        "cargas_quanticas": [[float(v) for v in linha] for linha in Wq[:10]],
    }
