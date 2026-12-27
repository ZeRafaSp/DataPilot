import os
import pandas as pd
import streamlit as st
from groq import Groq

MAX_HISTORY_MESSAGES = 10
MAX_PREVIEW_ROWS = 5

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
2. Nunca invente nomes de tabelas, colunas ou funções que não estejam no schema ou no perfil do arquivo fornecido; se faltar contexto, aponte a suposição.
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

def export_conversation_md(messages: list[dict], mode: str, filename: str | None = None) -> str:
    header = [
        "# Relatório DataPilot",
        f"- **Modo:** {mode}",
        f"- **Arquivo analisado:** {filename or 'Nenhum'}",
        "",
        "---",
        "",
    ]
    body = []
    for msg in messages:
        role_label = "Usuário" if msg.get("role") == "user" else "DataPilot"
        body.append(f"## {role_label}\n\n{msg.get('content', '')}\n")
    return "\n".join(header + body)


@st.cache_data(show_spinner=False)
def load_uploaded_dataframe(
    file_bytes: bytes,
    filename: str,
    header_row: int = 0,
    drop_empty_rows: bool = True,
) -> pd.DataFrame:
    lower = filename.lower()
    buffer = pd.io.common.BytesIO(file_bytes)

    if lower.endswith(".csv"):
        try:
            df = pd.read_csv(buffer, header=header_row)
        except UnicodeDecodeError:
            buffer.seek(0)
            df = pd.read_csv(buffer, header=header_row, encoding="latin1")
    else:
        df = pd.read_excel(buffer, header=header_row)

    if drop_empty_rows:
        df = df.dropna(how="all").reset_index(drop=True)

    return df


def build_dataframe_profile(df: pd.DataFrame, filename: str) -> str:
    null_counts = df.isnull().sum()
    dup_count = int(df.duplicated().sum())

    col_lines = []
    for col in df.columns:
        n_null = int(null_counts[col])
        pct_null = (n_null / len(df) * 100) if len(df) else 0.0
        col_lines.append(f"- {col} ({df[col].dtype}): {n_null} nulos ({pct_null:.1f}%)")

    sample_csv = df.head(MAX_PREVIEW_ROWS).to_csv(index=False)

    return (
        f"Arquivo: {filename}\n"
        f"Dimensões: {len(df)} linhas x {len(df.columns)} colunas\n"
        f"Linhas duplicadas exatas: {dup_count}\n"
        f"Colunas e nulos:\n" + "\n".join(col_lines[:40]) + "\n"
        f"Amostra (até {MAX_PREVIEW_ROWS} linhas):\n{sample_csv}"
    )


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
        height=120,
        placeholder="Ex.: orders(order_id PK, customer_id FK, status, total_amount, created_at)",
    )

    uploaded_file = st.file_uploader(
        "Upload CSV ou Excel (opcional)",
        type=["csv", "xlsx", "xls"],
        help="Gera um perfil leve de colunas, nulos e duplicidade para o contexto.",
    )

    header_row = st.number_input(
        "Linha do cabeçalho (0 = 1ª linha)",
        min_value=0,
        max_value=20,
        value=0,
        step=1,
        help="Para planilhas com título/banner antes das colunas (ex.: Prospeccao_Comercial_Industrias_Quimicas_SP.xlsx), use 3.",
    )
    drop_empty_rows = st.checkbox(
        "Remover linhas totalmente vazias",
        value=True,
    )

    sidebar_actions = st.empty()

 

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
st.caption("Auditoria de PostgreSQL, regras de qualidade, análise de arquivos e apoio a BI/Analytics.")

file_profile = "Nenhum arquivo carregado."
if uploaded_file is not None:
    try:
        df_uploaded = load_uploaded_dataframe(
            file_bytes=uploaded_file.getvalue(),
            filename=uploaded_file.name,
            header_row=header_row,
            drop_empty_rows=drop_empty_rows
        )
        file_profile = build_dataframe_profile(df_uploaded, uploaded_file.name)

        c1, c2, c3 = st.columns(3)
        c1.metric("Linhas", f"{len(df_uploaded):,}")
        c2.metric("Colunas", len(df_uploaded.columns))
        c3.metric("Duplicadas", int(df_uploaded.duplicated().sum()))

        with st.expander(f"Prévia do arquivo: {uploaded_file.name}", expanded=False):
            st.dataframe(df_uploaded.head(20), use_container_width=True)
    except Exception as e:
        st.error(f"Não foi possível ler o arquivo enviado: {e}")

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

if prompt := st.chat_input("Cole sua query, dúvida de modelagem ou pergunte sobre o arquivo..."):
    if not client:
        st.warning("Configure `GROQ_API_KEY` nos Secrets ou insira sua chave na barra lateral.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    system_content = (
        f"{BASE_SYSTEM_PROMPT}\n"
        f"Modo ativo: {mode} — {MODE_INSTRUCTIONS[mode]}\n"
        f"Schema de referência:\n{schema_context.strip() or 'Não informado.'}\n"
        f"Perfil do arquivo carregado:\n{file_profile}"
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
                    max_tokens=4096,
                )
                resposta = chat_completion.choices[0].message.content
                st.markdown(resposta)
                st.session_state.messages.append({"role": "assistant", "content": resposta})
            except Exception as e:
                st.error(f"Erro na chamada à API da Groq: {e}")

if st.session_state.get("messages"):
  with sidebar_actions.container():
    col_clear, col_dl = st.columns(2)

    with col_clear:
        if st.button("Limpar conversa", use_container_width=True):
            st.session_state.messages = []
            st.session_state.last_mode = mode
            st.rerun()

    with col_dl:
        if st.session_state.get("messages"):
            current_file = uploaded_file.name if uploaded_file is not None else None
            md_content = export_conversation_md(
                st.session_state.messages,
                mode,
                current_file,
            )
            st.download_button(
                label="📥 Baixar (.md)",
                data=md_content,
                file_name="datapilot_diagnostico.md",
                mime="text/markdown",
                use_container_width=True,
            )