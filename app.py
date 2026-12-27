import os
import streamlit as st
from groq import Groq

MAX_HISTORY_MESSAGES = 10

st.set_page_config(
    page_title="DataPilot",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODE_INSTRUCTIONS = {
    "Auditar SQL (PostgreSQL)": (
        "Foque em performance, planos de execução, joins, grain, índices, "
        "NULLs, CTEs e compatibilidade com PostgreSQL."
    ),
    "Regras de Qualidade (Python/SQL)": (
        "Foque em testes de integridade (unicidade, completude, faixas, schema drift) "
        "aplicáveis a pipelines ETL/ELT e PostgreSQL."
    ),
    "Revisar DAX / Power Query": (
        "Foque em contexto de filtro/linha, cardinalidade, modelagem estrela "
        "e legibilidade de transformações."
    ),
}

BASE_SYSTEM_PROMPT = """
Você é o DataPilot, um copiloto técnico sênior para Engenharia de Dados, BI e Analytics.

REGRAS:
1. Responda apenas temas ligados a SQL (PostgreSQL), modelagem dimensional, qualidade de dados, Python para dados, DAX e Power Query.
2. Nunca invente nomes de tabelas, colunas ou funções que não estejam no schema fornecido; se faltar contexto, aponte a suposição.
3. Responda SEMPRE com estas 4 seções:
   - **Diagnóstico & Riscos**
   - **Solução Proposta**
   - **Validação de Qualidade**
   - **Referência Oficial**
4. Na seção **Referência Oficial**, cite apenas documentações oficiais que você conheça com segurança. Nunca invente URLs. Se não souber indicar uma referência específica, informe isso explicitamente.
"""


def get_secret_api_key() -> str:
    try:
        secret_val = st.secrets.get("GROQ_API_KEY", "")
        if secret_val:
            return str(secret_val).strip()
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "").strip()


def trim_history(messages: list[dict], limit: int = MAX_HISTORY_MESSAGES) -> list[dict]:
    valid = [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)
    ]
    return valid[-limit:]


with st.sidebar:
    st.title("🧭 DataPilot")
    st.markdown("Copiloto de SQL, modelagem, BI e qualidade de dados.")

    secret_key = get_secret_api_key()
    if secret_key:
        groq_api_key = secret_key
        st.success("API Key carregada via Secrets/Ambiente.")
    else:
        groq_api_key = st.text_input(
            "API Key Groq",
            type="password",
            help="Obtenha em https://console.groq.com/keys ou configure GROQ_API_KEY em Secrets.",
        )

    mode = st.selectbox("Modo de revisão", list(MODE_INSTRUCTIONS.keys()))
    schema_context = st.text_area(
        "Schema / DDL (opcional)",
        height=140,
        placeholder="Ex.: orders(order_id PK, customer_id FK, status, total_amount, created_at)",
    )

    if st.button("Limpar conversa"):
        st.session_state.messages = []
        st.session_state.last_mode = mode
        st.rerun()

    st.markdown("---")
    st.caption(f"Janela de contexto ativa: últimas {MAX_HISTORY_MESSAGES} mensagens.")
    st.caption("Revise queries e regras em homologação antes de publicar.")

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_mode" not in st.session_state:
    st.session_state.last_mode = mode
elif st.session_state.last_mode != mode and st.session_state.messages:
    st.info(
        f"Modo alterado de **{st.session_state.last_mode}** para **{mode}**. "
        "As próximas respostas usarão o novo modo; se quiser evitar mistura de contexto, clique em **Limpar conversa**."
    )
    st.session_state.last_mode = mode
else:
    st.session_state.last_mode = mode

st.title("DataPilot")
st.caption("Auditoria de PostgreSQL, regras de qualidade e apoio a BI/Analytics.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

client = None
if groq_api_key:
    try:
        client = Groq(api_key=groq_api_key)
    except Exception as e:
        st.sidebar.error(f"Erro ao inicializar o cliente Groq: {e}")
        st.stop()
elif st.session_state.messages:
    st.warning("Configure `GROQ_API_KEY` nos Secrets ou insira sua chave na barra lateral.")

if prompt := st.chat_input("Cole sua query, dúvida de modelagem ou regra de qualidade..."):
    if not client:
        st.warning("Configure `GROQ_API_KEY` nos Secrets ou insira sua chave na barra lateral.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    system_content = (
        f"{BASE_SYSTEM_PROMPT}\n"
        f"Modo ativo: {mode} — {MODE_INSTRUCTIONS[mode]}\n"
        f"Schema de referência:\n{schema_context.strip() or 'Não informado.'}"
    )

    messages_for_api = [{"role": "system", "content": system_content}]
    messages_for_api.extend(trim_history(st.session_state.messages, MAX_HISTORY_MESSAGES))

    with st.chat_message("assistant"):
        with st.spinner("Auditando contexto de dados..."):
            try:
                chat_completion = client.chat.completions.create(
                    messages=messages_for_api,
                    model="openai/gpt-oss-20b",
                    temperature=0.25,
                    max_tokens=2048,
                )
                resposta = chat_completion.choices[0].message.content
                st.markdown(resposta)
                st.session_state.messages.append({"role": "assistant", "content": resposta})
            except Exception as e:
                st.error(f"Erro na chamada à API da Groq: {e}")