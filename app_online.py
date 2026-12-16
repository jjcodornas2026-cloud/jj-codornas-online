import streamlit as st
import sqlite3
import datetime
import pandas as pd
from fpdf import FPDF

# ==========================================
# CONEXÃO E MIGRAÇÃO AUTOMÁTICA DO BANCO
# ==========================================
def get_conn():
    return sqlite3.connect('jj_codornas.db', check_same_thread=False)

conn = get_conn()
c = conn.cursor()

# 1. Criação segura das tabelas
c.execute('''CREATE TABLE IF NOT EXISTS incubacao (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ave TEXT, qtd_ovos INTEGER, data_inicio TEXT,
    dias_incubacao INTEGER, data_eclosao TEXT, status TEXT)''')

c.execute('''CREATE TABLE IF NOT EXISTS vendas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produto TEXT, qtd REAL, valor_unit REAL, desconto REAL,
    valor_total REAL, tipo_pagamento TEXT, status_pagamento TEXT,
    cliente TEXT, data TEXT)''')

c.execute('''CREATE TABLE IF NOT EXISTS estoque (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produto TEXT UNIQUE, categoria TEXT, quantidade INTEGER,
    preco_unit REAL, estoque_min INTEGER, unidade TEXT)''')

# 2. Função de migração automática
def verificar_e_adicionar_coluna(tabela, coluna, tipo):
    c.execute(f"PRAGMA table_info({tabela})")
    colunas = [row[1] for row in c.fetchall()]
    if coluna not in colunas:
        c.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")
        conn.commit()

verificar_e_adicionar_coluna("incubacao", "qtd_ovos", "INTEGER DEFAULT 0")
verificar_e_adicionar_coluna("incubacao", "data_inicio", "TEXT")
verificar_e_adicionar_coluna("incubacao", "dias_incubacao", "INTEGER DEFAULT 17")
verificar_e_adicionar_coluna("incubacao", "data_eclosao", "TEXT")
verificar_e_adicionar_coluna("incubacao", "status", "TEXT DEFAULT 'Incubando'")

verificar_e_adicionar_coluna("vendas", "desconto", "REAL DEFAULT 0")
verificar_e_adicionar_coluna("vendas", "cliente", "TEXT DEFAULT 'Consumidor Final'")
verificar_e_adicionar_coluna("vendas", "tipo_pagamento", "TEXT DEFAULT 'À Vista'")
verificar_e_adicionar_coluna("vendas", "status_pagamento", "TEXT DEFAULT 'Quitado'")
verificar_e_adicionar_coluna("vendas", "estoque_baixado", "INTEGER DEFAULT 1")

conn.commit()

# ==========================================
# PALETA RURAL (PALHA CLARA / PALHA ESCURA)
# ==========================================
PALHA_CLARA = "#F5E6C8"
PALHA_ESCURA = "#C9A96A"
MARROM = "#3E2723"
VERDE = "#2E7D32"
OURO = "#D4A017"
VERMELHO = "#B71C1C"

st.set_page_config(page_title="JJ Codornas Online", page_icon="🐦", layout="wide")

st.markdown(f"""
<style>
    .stApp {{ background-color: #FAF3E0; }}
    .titulo-jj {{
        text-align: center;
        color: {PALHA_CLARA};
        background-color: {MARROM};
        padding: 18px;
        border-radius: 12px;
        font-size: 42px;
        font-weight: bold;
        letter-spacing: 3px;
        text-shadow: 2px 2px 6px #000;
    }}
    .subtitulo-jj {{
        text-align: center;
        color: {OURO};
        font-style: italic;
        margin-top: 6px;
        font-size: 18px;
    }}
    section[data-testid="stSidebar"] {{
        background-color: {PALHA_ESCURA};
    }}
    section[data-testid="stSidebar"] * {{
        color: {MARROM} !important;
        font-weight: 600;
    }}
    .stButton > button {{
        background-color: {VERDE};
        color: white;
        font-weight: bold;
        border-radius: 8px;
        padding: 8px 18px;
    }}
    .stButton > button:hover {{
        background-color: {OURO};
        color: {MARROM};
    }}
    .stMetric {{
        background-color: {PALHA_CLARA};
        padding: 12px;
        border-radius: 10px;
        border: 2px solid {PALHA_ESCURA};
    }}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="titulo-jj">🐦 JJ CODORNAS</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitulo-jj">Criatório Julcelio & Júlio — Do Sítio para sua Mesa!</div>', unsafe_allow_html=True)

menu = st.sidebar.selectbox("🌾 Menu", ["🥚 Incubação", "💰 Vendas", "📦 Estoque", "📊 Relatórios"])

# ==========================================
# FUNÇÃO PARA GERAR PDF EM MEMÓRIA
# ==========================================
def gerar_pdf_bytes(venda):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "JJ CODORNAS - CRIATÓRIO JULCELIO & JÚLIO", ln=True, align="C")
    pdf.set_font("Arial", "", 9)
    pdf.cell(0, 5, "Rua Aberto Scharlé, 789 - João Monlevade/MG | Tel: (31) 99234-8963", ln=True, align="C")
    pdf.ln(5)

    def escrever_via(titulo_via):
        pdf.set_font("Arial", "B", 12)
        pdf.set_fill_color(245, 230, 200)
        pdf.cell(0, 8, f"RECIBO - {titulo_via}", ln=True, align="C", fill=True)
        pdf.set_font("Courier", "", 10)
        pdf.ln(2)
        pdf.cell(0, 6, f"Data: {venda['data']}", ln=True)
        pdf.cell(0, 6, f"Cliente: {venda['cliente']}", ln=True)
        pdf.cell(0, 6, "----------------------------------------", ln=True)
        pdf.cell(0, 6, f"Produto: {venda['produto']}", ln=True)
        pdf.cell(0, 6, f"Quantidade: {venda['qtd']} | Valor Unit: R$ {venda['valor_unit']:.2f}", ln=True)
        pdf.cell(0, 6, f"Desconto: R$ {venda['desconto']:.2f}", ln=True)
        pdf.set_font("Courier", "B", 11)
        pdf.cell(0, 7, f"TOTAL: R$ {venda['valor_total']:.2f}", ln=True)
        pdf.set_font("Courier", "", 10)
        pdf.cell(0, 6, f"Pagamento: {venda['tipo_pagamento']} ({venda['status_pagamento']})", ln=True)
        pdf.cell(0, 6, "----------------------------------------", ln=True)
        pdf.cell(0, 10, "Assinatura: ______________________________", ln=True)
        pdf.ln(3)

    escrever_via("VIA DO CLIENTE")
    pdf.ln(10)
    pdf.set_dash_pattern(dash=2, gap=2)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(10)
    escrever_via("VIA DO ESTABELECIMENTO")

    return bytes(pdf.output(dest='S').encode('latin-1'))

# ------------------ INCUBAÇÃO ------------------
if menu == "🥚 Incubação":
    st.subheader("Cadastrar Incubação")

    col1, col2, col3 = st.columns(3)
    with col1:
        ave = st.selectbox("Ave", ["Codorna", "Galinha"])
    with col2:
        qtd = st.number_input("Quantidade de Ovos", min_value=1, step=1, format="%d")
    with col3:
        data_inicio_input = st.date_input("Data de Início", value=datetime.date.today(), format="DD/MM/YYYY")

    dias = 17 if ave == "Codorna" else 21
    data_inicio = data_inicio_input.strftime("%d/%m/%Y")
    data_eclosao = (data_inicio_input + datetime.timedelta(days=dias)).strftime("%d/%m/%Y")

    st.info(f"📅 **Início:** {data_inicio}  |  🐣 **Eclosão prevista:** {data_eclosao}  ({dias} dias de incubação)")

    if st.button("Iniciar Incubação"):
        c.execute("""INSERT INTO incubacao 
            (ave, qtd_ovos, data_inicio, dias_incubacao, data_eclosao, status)
            VALUES (?,?,?,?,?,?)""",
            (ave, int(qtd), data_inicio, dias, data_eclosao, "Incubando"))
        conn.commit()
        st.success(f"Incubação de {ave} iniciada! Início: {data_inicio} — Eclosão: {data_eclosao}")

    st.subheader("Incubações Ativas")
    df = pd.read_sql_query("""
        SELECT id AS ID, ave AS Ave, qtd_ovos AS Qtd,
               data_inicio AS "Data Início",
               data_eclosao AS "Data Final (Eclosão)",
               dias_incubacao AS Dias, status AS Status
        FROM incubacao ORDER BY id DESC
    """, conn)
    st.dataframe(df, use_container_width=True)

# ------------------ VENDAS ------------------
elif menu == "💰 Vendas":
    st.subheader("Registrar Venda (Baixa Automática no Estoque)")

    df_est = pd.read_sql_query("SELECT produto, quantidade, preco_unit, unidade FROM estoque ORDER BY produto", conn)
    lista_produtos = df_est['produto'].tolist() if not df_est.empty else []

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        cliente = st.text_input("Cliente", "Consumidor Final")
    with col2:
        if lista_produtos:
            prod = st.selectbox("Produto (do Estoque)", lista_produtos)
            preco_sugerido = float(df_est.loc[df_est['produto'] == prod, 'preco_unit'].values[0])
            qtd_disponivel = int(df_est.loc[df_est['produto'] == prod, 'quantidade'].values[0])
            st.caption(f"Disponível em estoque: **{qtd_disponivel}** {df_est.loc[df_est['produto'] == prod, 'unidade'].values[0]}")
        else:
            prod = st.text_input("Produto (sem estoque cadastrado)", "Ovos de Codorna")
            preco_sugerido = 0.0
            qtd_disponivel = None

    with col3:
        qtd = st.number_input("Quantidade", min_value=1, step=1, format="%d")
    with col4:
        v_unit = st.number_input("Valor Unitário (R$)", min_value=0.0, step=0.5)

    col5, col6 = st.columns(2)
    with col5:
        desc = st.number_input("Desconto (R$)", min_value=0.0, step=0.5)
    with col6:
        tipo = st.selectbox("Pagamento", ["À Vista", "A Prazo"])

    if st.button("Registrar Venda"):
        if qtd <= 0:
            st.warning("Informe uma quantidade válida.")
        elif lista_produtos and qtd_disponivel is not None and qtd > qtd_disponivel:
            st.error(f"❌ Estoque insuficiente! Disponível: {qtd_disponivel} — Solicitado: {qtd}")
        else:
            total = (int(qtd) * v_unit) - desc
            status = "Pendente" if tipo == "A Prazo" else "Quitado"
            data = datetime.date.today().strftime("%d/%m/%Y")
            c.execute("""INSERT INTO vendas 
                (produto, qtd, valor_unit, desconto, valor_total, tipo_pagamento, status_pagamento, cliente, data, estoque_baixado)
                VALUES (?,?,?,?,?,?,?,?,?,1)""",
                (prod, int(qtd), v_unit, desc, total, tipo, status, cliente, data))
            c.execute("UPDATE estoque SET quantidade = quantidade - ? WHERE produto = ?", (int(qtd), prod))
            conn.commit()
            st.success(f"Venda registrada! Total: R$ {total:.2f} ({tipo}). Estoque atualizado.")

    st.subheader("Últimas Vendas")
    df_vendas = pd.read_sql_query("""
        SELECT id AS ID, cliente AS Cliente, produto AS Produto, qtd AS Qtd,
               valor_unit AS "V.Unit", desconto AS Desc, valor_total AS Total,
               tipo_pagamento AS Pagamento, status_pagamento AS Status, data AS Data
        FROM vendas ORDER BY id DESC
    """, conn)
    st.dataframe(df_vendas, use_container_width=True)

    st.markdown("### 🛠️ Ações em Vendas Existentes")
    if not df_vendas.empty:
        venda_id_sel = st.selectbox("Selecione o ID da Venda:", df_vendas['ID'].tolist(), key="sel_venda_acao")
        venda_row = df_vendas[df_vendas['ID'] == venda_id_sel].iloc[0]

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("💵 Quitar Venda (se Pendente)"):
                if venda_row['Status'] == 'Quitado':
                    st.info("Esta venda já está quitada.")
                else:
                    c.execute("UPDATE vendas SET status_pagamento='Quitado' WHERE id=?", (venda_id_sel,))
                    conn.commit()
                    st.success("Venda quitada com sucesso!")
                    st.rerun()

        with col_b:
            if st.button("❌ Estornar / Cancelar Venda"):
                c.execute("SELECT estoque_baixado FROM vendas WHERE id=?", (venda_id_sel,))
                baixado = c.fetchone()[0]
                if venda_row['Status'] == 'Cancelada' or baixado == 0:
                    st.warning("Esta venda já foi cancelada/estornada.")
                else:
                    c.execute("UPDATE vendas SET status_pagamento='Cancelada', estoque_baixado=0 WHERE id=?", (venda_id_sel,))
                    c.execute("UPDATE estoque SET quantidade = quantidade + ? WHERE produto = ?",
                              (int(venda_row['Qtd']), venda_row['Produto']))
                    conn.commit()
                    st.success(f"Venda #{venda_id_sel} cancelada! {int(venda_row['Qtd'])} un. de '{venda_row['Produto']}' devolvidas ao estoque.")
                    st.rerun()

        st.markdown("#### 📄 Gerar Recibo em PDF (Duas Vias) para esta venda")
        venda_dict = df_vendas[df_vendas['ID'] == venda_id_sel].iloc[0].to_dict()
        venda_para_pdf = {
            'data': venda_dict['Data'],
            'cliente': venda_dict['Cliente'],
            'produto': venda_dict['Produto'],
            'qtd': venda_dict['Qtd'],
            'valor_unit': venda_dict['V.Unit'],
            'desconto': venda_dict['Desc'],
            'valor_total': venda_dict['Total'],
            'tipo_pagamento': venda_dict['Pagamento'],
            'status_pagamento': venda_dict['Status'],
        }
        pdf_bytes = gerar_pdf_bytes(venda_para_pdf)
        st.download_button(
            label="⬇️ Baixar Recibo PDF (Duas Vias)",
            data=pdf_bytes,
            file_name=f"recibo_jj_{venda_id_sel}_{datetime.date.today()}.pdf",
            mime="application/pdf"
        )

# ------------------ ESTOQUE EDITÁVEL ------------------
elif menu == "📦 Estoque":
    st.subheader("Cadastro e Controle de Estoque")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        prod_est = st.text_input("Produto", key="est_prod")
    with col2:
        cat_est = st.selectbox("Categoria", ["Ovos", "Ração", "Insumos", "Aves", "Outros"], key="est_cat")
    with col3:
        qtd_est = st.number_input("Quantidade", min_value=0, step=1, format="%d", key="est_qtd")
    with col4:
        preco_est = st.number_input("Preço Unit (R$)", min_value=0.0, step=0.5, key="est_preco")
    with col5:
        min_est = st.number_input("Estoque Mín.", min_value=0, step=1, format="%d", key="est_min")

    unidade_est = st.selectbox("Unidade", ["Unidade", "Dúzia", "Bandeja (30)", "Kg", "Saco"], key="est_unid")

    if st.button("Adicionar ou Atualizar Produto"):
        if not prod_est:
            st.warning("Informe o nome do produto.")
        else:
            try:
                c.execute("""INSERT INTO estoque (produto, categoria, quantidade, preco_unit, estoque_min, unidade)
                             VALUES (?,?,?,?,?,?)
                             ON CONFLICT(produto) DO UPDATE SET
                             categoria=excluded.categoria,
                             quantidade=excluded.quantidade,
                             preco_unit=excluded.preco_unit,
                             estoque_min=excluded.estoque_min,
                             unidade=excluded.unidade""",
                          (prod_est, cat_est, int(qtd_est), preco_est, int(min_est), unidade_est))
                conn.commit()
                st.success(f"Produto '{prod_est}' salvo/atualizado com sucesso!")
            except Exception as e:
                st.error(f"Erro ao salvar: {e}")

    st.markdown("### ✏️ Editar Estoque Diretamente na Tabela")
    df_est = pd.read_sql_query("SELECT * FROM estoque ORDER BY produto", conn)

    if df_est.empty:
        st.info("Nenhum produto cadastrado no estoque ainda.")
    else:
        edited_df = st.data_editor(
            df_est,
            num_rows="dynamic",
            use_container_width=True,
            key="editor_estoque",
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True, format="%d"),
                "produto": st.column_config.TextColumn("Produto"),
                "categoria": st.column_config.SelectboxColumn("Categoria", options=["Ovos", "Ração", "Insumos", "Aves", "Outros"]),
                "quantidade": st.column_config.NumberColumn("Quantidade", min_value=0, step=1, format="%d"),
                "preco_unit": st.column_config.NumberColumn("Preço Unit (R$)", format="R$ %.2f"),
                "estoque_min": st.column_config.NumberColumn("Estoque Mín.", min_value=0, step=1, format="%d"),
                "unidade": st.column_config.SelectboxColumn("Unidade", options=["Unidade", "Dúzia", "Bandeja (30)", "Kg", "Saco"]),
            }
        )

        if st.button("💾 Salvar Alterações no Estoque"):
            try:
                for idx, row in edited_df.iterrows():
                    if pd.notna(row['id']):
                        c.execute("""UPDATE estoque SET produto=?, categoria=?, quantidade=?, preco_unit=?, estoque_min=?, unidade=?
                                     WHERE id=?""",
                                  (row['produto'], row['categoria'], int(row['quantidade']), row['preco_unit'], int(row['estoque_min']), row['unidade'], int(row['id'])))
                    else:
                        c.execute("""INSERT INTO estoque (produto, categoria, quantidade, preco_unit, estoque_min, unidade)
                                     VALUES (?,?,?,?,?,?)""",
                                  (row['produto'], row['categoria'], int(row['quantidade']), row['preco_unit'], int(row['estoque_min']), row['unidade']))
                conn.commit()
                st.success("Alterações salvas com sucesso!")
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao salvar alterações: {e}")

        baixos = df_est[df_est['quantidade'] <= df_est['estoque_min']]
        if not baixos.empty:
            st.warning("⚠️ Produtos com estoque baixo:\n" + "\n".join([f"- {r['produto']} (Qtd: {r['quantidade']} / Mín: {r['estoque_min']})" for _, r in baixos.iterrows()]))

# ------------------ RELATÓRIOS ------------------
elif menu == "📊 Relatórios":
    st.subheader("📊 Resumo Geral e Datas de Incubação")

    df_inc = pd.read_sql_query("SELECT * FROM incubacao", conn)
    df_ven = pd.read_sql_query("SELECT * FROM vendas", conn)
    df_est = pd.read_sql_query("SELECT * FROM estoque", conn)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Incubações", len(df_inc))
    col2.metric("Ovos Incubados", int(df_inc['qtd_ovos'].sum()) if not df_inc.empty else 0)
    col3.metric("Total Vendido (R$)", f"{df_ven['valor_total'].sum():.2f}" if not df_ven.empty else "0.00")
    col4.metric("Itens em Estoque", int(df_est['quantidade'].sum()) if not df_est.empty else 0)

    st.markdown("### 🥚 Detalhamento das Incubações (Data Início x Data Final)")
    if not df_inc.empty:
        df_inc_detalhe = pd.read_sql_query("""
            SELECT id AS ID, ave AS Ave, qtd_ovos AS Qtd,
                   data_inicio AS "Data Início",
                   dias_incubacao AS "Dias Incubação",
                   data_eclosao AS "Data Final (Eclosão)",
                   status AS Status
            FROM incubacao ORDER BY id DESC
        """, conn)
        st.dataframe(df_inc_detalhe, use_container_width=True)
    else:
        st.info("Nenhuma incubação registrada ainda.")