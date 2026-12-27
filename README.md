# 🧭 DataPilot

Copiloto técnico em **Streamlit + Groq** voltado para **Engenharia de Dados, BI e Analytics**, com foco em auditoria de SQL (PostgreSQL), regras de qualidade de dados, revisão de DAX/Power Query e inspeção de arquivos CSV/Excel via Pandas[cite: 1, 2, 3].

URL pública: https://datapilot-ia.streamlit.app [cite: 2, 3].

[![Streamlit App](https://img.shields.io/badge/Streamlit-datapilot--ia-FF4B4B?logo=streamlit&logoColor=white)](https://datapilot-ia.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Groq API](https://img.shields.io/badge/LLM-Groq-F55036)](https://console.groq.com/)

## ✨ Funcionalidades

* **Modos especializados de revisão:** alterna instruções do sistema entre *Auditar SQL (PostgreSQL)*, *Regras de Qualidade (Python/SQL)* e *Revisar DAX / Power Query*, com aviso de troca de modo para evitar mistura de contexto.
* **Contexto de schema/DDL:** campo opcional para informar tabelas, chaves e relacionamentos antes da auditoria.
* **Upload e profiling com Pandas:** leitura de `.csv`, `.xlsx` e `.xls` com cache (`@st.cache_data`), métricas de linhas/colunas/duplicadas, prévia interativa e seleção de linha do cabeçalho (`header_row`) para planilhas com banner inicial (como `Prospeccao_Comercial_Industrias_Quimicas_SP.xlsx`)[cite: 2, 3].
* **Controle de contexto e anti-alucinação:** janela deslizante de mensagens (`MAX_HISTORY_MESSAGES = 10`), `max_tokens = 4096`, estrutura fixa em 4 seções (*Diagnóstico & Riscos*, *Solução Proposta*, *Validação de Qualidade* e *Referência Oficial*) e instrução para não inventar URLs.
* **Credenciais em camadas:** prioridade para `st.secrets["GROQ_API_KEY"]` e `os.getenv("GROQ_API_KEY")`, com fallback por campo de senha na barra lateral[cite: 2, 3].
* **Ações rápidas na sidebar:** botões *Limpar conversa* e *Baixar (.md)* lado a lado para exportar o diagnóstico completo.

## 🖼️ Demonstração

| Barra lateral e controles | Upload e prévia de Excel |
| :---: | :---: |
| ![Sidebar do DataPilot](screenshots/sidebar.png) | ![Carregamento de Excel no DataPilot](screenshots/carregamentoexcel.png) |

## 🧱 Arquitetura e estrutura

```text
DataPilot/
├── screenshots/
│   ├── sidebar.png
│   └── carregamentoexcel.png
├── app.py
├── requirements.txt
└── README.md
```

---

## Execução local
```bash
git clone [https://github.com/ZeRafaSp/DataPilot.git](https://github.com/ZeRafaSp/DataPilot.git)
cd DataPilot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run app.py
```

---

## Autor

**José Rafael Santos Pereira**

Analista de Dados | Ciência de Dados | Inteligência Artificial | Streamlit | Groq | Python | SQL | PostgreSQL

Projeto desenvolvido como parte do portfólio de estudos em Dados, IA e Qualidade de Dados.

LinkedIn: https://www.linkedin.com/in/rafaelsantospereirarsp/

GitHub: https://github.com/ZeRafaSp/

