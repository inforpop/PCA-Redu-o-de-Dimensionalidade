# PCA — Redução de Dimensionalidade (Computação Clássica e Quântica)

📞 Meus Contatos: [www.inforpop.com](https://www.inforpop.com)
📱 WhatsApp: [55 21 99961-8643](https://wa.me/5521999618643)
✉️ Email: [inforpop@hotmail.com](mailto:inforpop@hotmail.com)
🔗 LinkedIn: [Pedro Paulo Ribeiro](https://www.linkedin.com/in/pedro-paulo-ribeiro-pcd-1451498/)

![Qualidade · Agilidade · Simplicidade — Diploma de Ciência de Dados](static/img/diploma_qualidade.png)

Projeto prático em Python/Flask com um dashboard de duas abas:

| Aba | O que faz |
|---|---|
| 🖥️ **Computação Clássica** | PCA com scikit-learn: variância explicada (individual e acumulada), projeções 2D e 3D, erro de reconstrução, mapa de cargas, biplot e atributos mais influentes. |
| ⚛️ **Computação Quântica** | qPCA (Lloyd, Mohseni e Rebentrost, 2014) simulado em NumPy: codificação por amplitude, matriz densidade ρ, circuito de estimação de fase, histograma de medições, autovalores quântico × clássico, fidelidade dos autovetores e projeção com os componentes quânticos. |

Conjuntos de exemplo: Iris, Vinhos, Câncer de mama e Dígitos 8x8 — ou envie o seu próprio **CSV** (vírgula ou ponto e vírgula; até 5 000 linhas e 64 colunas numéricas).

## Estrutura

```
pca-reducao-dimensionalidade/
├── app.py              # rotas Flask e API (/api/classico, /api/quantico)
├── pca_classico.py     # PCA clássico (scikit-learn)
├── pca_quantico.py     # qPCA: matriz densidade + QPE + tomografia (NumPy)
├── dados.py            # conjuntos de exemplo e leitura de CSV
├── templates/index.html
├── static/css/style.css
├── static/js/app.js    # gráficos Plotly e circuito em SVG
├── static/img/diploma_qualidade.png
├── tests/test_app.py
├── requirements.txt
├── Procfile
└── .python-version
```

## Rodar localmente (Windows)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Abra http://127.0.0.1:5000. Testes: `pip install pytest` e depois `pytest -q`.

## Implantar no Heroku

```bat
heroku login
git init
git add .
git commit -m "PCA clássico e quântico em Flask"
heroku create pca-inforpop
git push heroku main
heroku open
```

O `Procfile` sobe o app com `gunicorn app:app`, e o `.python-version` fixa o Python 3.12. Se o nome `pca-inforpop` já estiver em uso, troque por outro em `heroku create`. A rota `/saude` responde `{"status": "ok"}` para monitoramento.

## Sobre a parte quântica

O circuito é **simulado exatamente** (probabilidades da estimação de fase calculadas em NumPy) e as medições são amostradas com o número de *shots* escolhido, então o ruído estatístico é real; a decoerência de um hardware físico não está incluída. Isso mantém o app leve no Heroku, sem Qiskit.

- **Qubits de dados:** ⌈log₂ d⌉ (ex.: 64 atributos → 6 qubits).
- **Qubits de precisão (t):** resolução 1/2ᵗ na fase. Com poucos qubits, autovalores próximos caem no mesmo pico — experimente t = 4 e t = 9 no conjunto Dígitos.
- **Fidelidade |⟨q|c⟩|²:** sobreposição entre o componente quântico e o componente clássico correspondente (1,0 = idêntico).

---
© Pedro Paulo Ribeiro · [www.inforpop.com](https://www.inforpop.com)
