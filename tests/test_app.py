import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app  # noqa: E402

cliente = app.test_client()


def test_pagina():
    r = cliente.get("/")
    assert r.status_code == 200
    assert b"inforpop@hotmail.com" in r.data and b"diploma_qualidade.png" in r.data


def test_classico_todos_conjuntos():
    for c in ["iris", "wine", "cancer", "digits"]:
        j = cliente.post("/api/classico", data={"conjunto": c, "n_componentes": 3}).get_json()
        assert 0 < j["variancia_retida"] <= 1


def test_quantico_bate_com_classico():
    j = cliente.post("/api/quantico", data={"conjunto": "wine", "n_componentes": 3,
                                            "qubits_precisao": 8, "shots": 8192}).get_json()
    for linha in j["tabela"]:
        assert linha["fidelidade"] > 0.95
        assert abs(linha["lambda_quantico"] - linha["lambda_classico"]) < 0.02


def test_csv():
    csv = b"a;b;c;classe\n1;2;3;x\n2;3;5;y\n4;1;0;x\n5;5;5;y\n"
    j = cliente.post("/api/classico", data={"arquivo": (io.BytesIO(csv), "t.csv")}).get_json()
    assert j["n_atributos"] == 3
