"""PCA — Redução de Dimensionalidade | Dashboard Flask (Computação Clássica e Quântica).
Autor: Pedro Paulo Ribeiro — www.inforpop.com
"""
import os

from flask import Flask, jsonify, render_template, request

import dados
import pca_classico
import pca_quantico

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # CSV até 5 MB


def _int(nome, padrao, minimo, maximo):
    try:
        v = int(request.form.get(nome, padrao))
    except (TypeError, ValueError):
        v = padrao
    return max(minimo, min(maximo, v))


def _carregar():
    arquivo = request.files.get("arquivo")
    if arquivo and arquivo.filename:
        return dados.carregar_csv(arquivo.read(), request.form.get("coluna_rotulo") or None)
    return dados.carregar_conjunto(request.form.get("conjunto", "iris"))


def _sem_internos(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


@app.route("/")
def index():
    return render_template("index.html", conjuntos=dados.listar_conjuntos())


@app.post("/api/classico")
def api_classico():
    try:
        X, rot, atr, nome = _carregar()
        r = pca_classico.executar(
            X, rot, atr,
            n_componentes=_int("n_componentes", 2, 1, 64),
            padronizar=request.form.get("padronizar", "1") == "1",
        )
        r["conjunto"] = nome
        return jsonify(_sem_internos(r))
    except Exception as e:  # erros de dados voltam como mensagem para o usuário
        return jsonify({"erro": str(e)}), 400


@app.post("/api/quantico")
def api_quantico():
    try:
        X, rot, atr, nome = _carregar()
        padronizar = request.form.get("padronizar", "1") == "1"
        n_comp = _int("n_componentes", 2, 1, 8)
        ref = pca_classico.executar(X, rot, atr, n_componentes=n_comp, padronizar=padronizar)
        r = pca_quantico.executar(
            X, rot, atr,
            n_componentes=n_comp,
            padronizar=padronizar,
            qubits_precisao=_int("qubits_precisao", 6, 3, 10),
            shots=_int("shots", 4096, 256, 200000),
            autovetores_classicos=ref["_autovetores"],
        )
        r["conjunto"] = nome
        return jsonify(r)
    except Exception as e:
        return jsonify({"erro": str(e)}), 400


@app.get("/saude")
def saude():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
