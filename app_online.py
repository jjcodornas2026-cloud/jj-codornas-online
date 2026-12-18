import streamlit as st
import datetime
import pandas as pd
from fpdf import FPDF
from supabase import create_client
import urllib.parse
import json

# ==========================================
# CONEXÃO COM SUPABASE
# ==========================================
@st.cache_resource
def init_connection():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_connection()

# ==========================================
# CONFIGURAÇÃO DA PÁGINA E ESTILO RURAL
# ==========================================
PALHA_CLARA = "#F5E6C8"
PALHA_ESCURA = "#C9A96A"
MARROM = "#3E2723"
VERDE = "#2E7D32"
OURO = "#D4A017"

st.set_page_config(page_title="JJ Codornas Online", page_icon="🐦", layout="wide")

st.markdown(f"""
<style>
    .stApp {{ background-color: #FAF3E0; }}
    .titulo-jj {{
        text-align: center; color: {PALHA_CLARA}; background-color: {MARROM};
        padding: 16px; border-radius: 12px; font-size: 40px; font-weight: bold;
        letter-spacing: 3px; text-shadow: 2px 2px 6px #000;
    }}
    .subtitulo-jj {{
        text-align: center; color: {OURO}; font-style: italic; margin-top: 4px; font-size: 18px;
    }}
    section[data-testid="stSidebar"] {{ background-color: {PALHA_ESCURA}; }}
    section[data-testid="stSidebar"] * {{ color: {MARROM} !important; font-weight: 600; }}
    .stButton > button {{
        background-color: {VERDE}; color: white; font-weight: bold;
        border-radius: 8px; padding: 8px 18px;
    }}
    .stButton > button:hover {{ background-color: {OURO}; color: {MARROM}; }}
    .stMetric {{
        background-color: {PALHA_CLARA}; padding: 12px;
        border-radius: 10px; border: 2px solid {PALHA_ESCURA};
    }}
</style>
""", unsafe_allow_html=True)

# ==========================================
# FUNÇÃO DE LOGIN
# ==========================================
def fazer_login():
    st.markdown('<div class="titulo-jj">🐦 JJ CODORNAS</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitulo-jj">Acesso ao Sistema</div>', unsafe_allow_html=True)
    with st.form("login_form"):
        user = st.text_input("Usuário")
        senha = st.text_input("Senha", type="password")
        btn = st.form_submit_button("Entrar")
        if btn:
            res = supabase.table("usuarios").select("*").eq("user_nome", user).eq("senha", senha).execute()
            if res.data:
                st.session_state["logado"] = True
                st.session_state["usuario"] = res.data[0]["user_nome"]
                st.session_state["tipo"] = res.data[0]["tipo"]
                st.rerun()
            else:
                st.error("Usuário ou senha inválidos.")

if "logado" not in st.session_state:
    st.session_state["logado"] = False

if not st.session_state["logado"]:
    fazer_login()
    st.stop()

usuario_logado = st.session_state["usuario"]
tipo_usuario = st.session_state["tipo"]
is_master = (tipo_usuario == "Master")

st.markdown('<div class="titulo-jj">🐦 JJ CODORNAS</div>', unsafe_allow_html=True)
st.markdown(f'<div class="subtitulo-jj">Olá, {usuario_logado} ({tipo_usuario}) — Do Sítio para sua Mesa!</div>', unsafe_allow_html=True)

menu = st.sidebar.selectbox("🌾 Menu", [
    "📊 Dashboard", "🥚 Incubação", "💰 Vendas",
    "📦 Estoque", "💵 Caixa / Financeiro",
    "📋 Relatórios Completos", "💾 Backup", "👥 Usuários"
])

if st.sidebar.button("🚪 Sair"):
    st.session_state["logado"] = False
    st.rerun()

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================
def registrar_caixa(tipo, descricao, valor, origem="Sistema"):
    try:
        data = datetime.date.today().strftime("%d/%m/%Y")
        supabase.table("caixa").insert({
            "tipo": str(tipo), "descricao": str(descricao),
            "valor": float(valor), "data": data, "origem": str(origem)
        }).execute()
    except Exception:
        pass

def gerar_pdf_bytes(venda):
    pdf = FPDF(); pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "JJ CODORNAS - CRIATÓRIO JULCELIO & JÚLIO", ln=True, align="C")
    pdf.set_font("Arial", "", 9)
    pdf.cell(0, 5, "Rua Aberto Scharlé, 789 - João Monlevade/MG | Tel: (31) 99234-8963", ln=True, align="C")
    pdf.ln(5)
    def escrever_via(titulo_via):
        pdf.set_font("Arial", "B", 12); pdf.set_fill_color(245, 230, 200)
        pdf.cell(0, 8, f"RECIBO - {titulo_via}", ln=True, align="C", fill=True)
        pdf.set_font("Courier", "", 10); pdf.ln(2)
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
        pdf.cell(0, 10, "Assinatura: ______________________________", ln=True); pdf.ln(3)
    escrever_via("VIA DO CLIENTE")
    pdf.ln(10); pdf.line(10, pdf.get_y(), 200, pdf.get_y()); pdf.ln(10)
    escrever_via("VIA DO ESTABELECIMENTO")
    return bytes(pdf.output(dest='S').encode('latin-1'))

def filtrar_por_data(df, coluna_data, filtro_tipo, data_ref):
    if df.empty or filtro_tipo == "Tudo": return df
    df = df.copy()
    datas = pd.to_datetime(df[coluna_data], format="%d/%m/%Y", errors="coerce")
    if filtro_tipo == "Dia":
        mask = datas.dt.date == data_ref
    elif filtro_tipo == "Mês":
        mask = (datas.dt.month == data_ref.month) & (datas.dt.year == data_ref.year)
    elif filtro_tipo == "Ano":
        mask = datas.dt.year == data_ref.year
    else:
        mask = True
    return df[mask]

def controle_periodo(key_prefix):
    c1, c2, c3, c4 = st.columns(4)
    with c1: filtro = st.selectbox("Período", ["Dia", "Mês", "Ano", "Tudo"], key=f"{key_prefix}_filtro")
    hoje = datetime.date.today()
    with c2: dia = st.number_input("Dia", min_value=1, max_value=31, value=hoje.day, step=1, key=f"{key_prefix}_dia")
    with c3: mes = st.number_input("Mês", min_value=1, max_value=12, value=hoje.month, step=1, key=f"{key_prefix}_mes")
    with c4: ano = st.number_input("Ano", min_value=2000, max_value=2100, value=hoje.year, step=1, key=f"{key_prefix}_ano")
    try: data_ref = datetime.date(int(ano), int(mes), int(dia))
    except ValueError: data_ref = datetime.date(int(ano), int(mes), 28)
    return filtro, data_ref

def gerar_backup_json():
    tabelas = ["incubacao", "vendas", "estoque", "caixa", "configuracoes", "usuarios"]
    backup = {"data_backup": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")}
    for t in tabelas:
        res = supabase.table(t).select("*").execute()
        backup[t] = res.data
    return json.dumps(backup, ensure_ascii=False, indent=2).encode("utf-8")

def restaurar_backup_json(arquivo_json):
    dados = json.loads(arquivo_json.read().decode("utf-8"))
    tabelas = ["incubacao", "vendas", "estoque", "caixa", "configuracoes", "usuarios"]
    for t in tabelas:
        if t in dados and isinstance(dados[t], list):
            if t != "configuracoes":
                supabase.table(t).delete().neq("id", 0).execute()
            for item in dados[t]:
                item.pop("id", None)
                supabase.table(t).insert(item).execute()
    return True

# ==========================================
# ABA: DASHBOARD (CORRIGIDO)
# ==========================================
if menu == "📊 Dashboard":
    st.subheader("📊 Painel Geral - Resumo do Sistema")
    filtro, data_ref = controle_periodo("dash")

    df_inc = pd.DataFrame(supabase.table("incubacao").select("*").execute().data)
    df_ven = pd.DataFrame(supabase.table("vendas").select("*").execute().data)
    df_est = pd.DataFrame(supabase.table("estoque").select("*").execute().data)
    df_cx  = pd.DataFrame(supabase.table("caixa").select("*").execute().data)
    res_cfg = supabase.table("configuracoes").select("*").eq("chave", "saldo_inicial").execute()
    saldo_ini = float(res_cfg.data[0]["valor"]) if res_cfg.data else 0.0

    df_ven_f = filtrar_por_data(df_ven, "data", filtro, data_ref)
    df_cx_f  = filtrar_por_data(df_cx, "data", filtro, data_ref)
    df_inc_f = filtrar_por_data(df_inc, "data_inicio", filtro, data_ref)

    df_ven_validas = df_ven_f[df_ven_f['status_pagamento'] != 'Cancelada'] if not df_ven_f.empty else pd.DataFrame()

    # Entradas e Saídas do PERÍODO
    ent = float(df_cx_f[df_cx_f['tipo'] == 'Entrada']['valor'].sum()) if not df_cx_f.empty else 0.0
    sai = float(df_cx_f[df_cx_f['tipo'] == 'Saida']['valor'].sum()) if not df_cx_f.empty else 0.0

    # Saldo REAL em Caixa (sempre acumulado)
    ent_total = float(df_cx[df_cx['tipo'] == 'Entrada']['valor'].sum()) if not df_cx.empty else 0.0
    sai_total = float(df_cx[df_cx['tipo'] == 'Saida']['valor'].sum()) if not df_cx.empty else 0.0
    saldo_atual = saldo_ini + ent_total - sai_total

    # Incubações Ativas e Ovos SEMPRE globais (status Incubando)
    df_inc_ativas = df_inc[df_inc['status'] == 'Incubando'] if not df_inc.empty else pd.DataFrame()
    inc_ativas = len(df_inc_ativas)
    total_ovos = int(df_inc_ativas['qtd_ovos'].sum()) if not df_inc_ativas.empty else 0

    total_vendido = float(df_ven_validas['valor_total'].sum()) if not df_ven_validas.empty else 0.0
    qtd_vendas_validas = len(df_ven_validas)
    total_estoque = int(df_est['quantidade'].sum()) if not df_est.empty else 0

    st.caption(f"Período selecionado: **{filtro}** — Referência: **{data_ref.strftime('%d/%m/%Y')}**")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Saldo em Caixa", f"R$ {saldo_atual:.2f}")
    c2.metric("🛒 Total Vendido", f"R$ {total_vendido:.2f}")
    c3.metric("🥚 Incubações Ativas", inc_ativas)
    c4.metric("🐣 Ovos Incubados", total_ovos)

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("📦 Itens em Estoque", total_estoque)
    c6.metric("💰 Entradas Caixa (Período)", f"R$ {ent:.2f}")
    c7.metric("📉 Saídas Caixa (Período)", f"R$ {sai:.2f}")
    c8.metric("🧾 Total de Vendas", qtd_vendas_validas)

    st.markdown("### 📈 Visão Geral (Vendas x Entradas Caixa x Ovos)")
    graf_data = pd.DataFrame({
        "Categoria": ["Vendas (R$)", "Entradas Caixa (R$)", "Ovos Incubados"],
        "Valor": [total_vendido, ent, total_ovos]
    }).set_index("Categoria")
    st.bar_chart(graf_data)

    st.markdown("### 🕒 Últimas Atividades do Período")
    if not df_ven_validas.empty:
        st.write("**Últimas Vendas:**")
        st.dataframe(df_ven_validas[['id','cliente','produto','valor_total','data']].head(5), use_container_width=True)
    if not df_inc_ativas.empty:
        st.write("**Incubações em Andamento:**")
        st.dataframe(df_inc_ativas[['id','ave','qtd_ovos','data_inicio','data_eclosao','status']].head(5), use_container_width=True)

# ==========================================
# ABA: INCUBAÇÃO
# ==========================================
elif menu == "🥚 Incubação":
    st.subheader("Cadastrar Incubação")
    col1, col2, col3 = st.columns(3)
    with col1: ave = st.selectbox("Ave", ["Codorna", "Galinha"])
    with col2: qtd = st.number_input("Quantidade de Ovos", min_value=1, step=1, format="%d")
    with col3: data_inicio_input = st.date_input("Data de Início", value=datetime.date.today(), format="DD/MM/YYYY")
    dias = 17 if ave == "Codorna" else 21
    data_inicio = data_inicio_input.strftime("%d/%m/%Y")
    data_eclosao = (data_inicio_input + datetime.timedelta(days=dias)).strftime("%d/%m/%Y")
    st.info(f"📅 **Início:** {data_inicio}  |  🐣 **Eclosão prevista:** {data_eclosao} ({dias} dias)")

    col_b1, col_b2 = st.columns(2)
    with col_b1:
        if st.button("Iniciar Incubação"):
            supabase.table("incubacao").insert({
                "ave": ave, "qtd_ovos": int(qtd), "data_inicio": data_inicio,
                "dias_incubacao": dias, "data_eclosao": data_eclosao, "status": "Incubando"
            }).execute()
            st.success(f"Incubação de {ave} iniciada!"); st.rerun()
    with col_b2:
        if st.button("📲 Enviar Alerta WhatsApp"):
            msg = f"🥚 *JJ CODORNAS - Alerta de Incubação*\nAve: {ave}\nQtd: {qtd} ovos\nInício: {data_inicio}\nEclosão: {data_eclosao} ({dias} dias)"
            url = f"https://wa.me/5531992348963?text={urllib.parse.quote(msg)}"
            st.markdown(f"[Clique aqui para abrir o WhatsApp]({url})")

    st.subheader("Incubações Ativas")
    res = supabase.table("incubacao").select("*").order("id", desc=True).execute()
    df = pd.DataFrame(res.data)
    if not df.empty:
        df = df.rename(columns={"id":"ID","ave":"Ave","qtd_ovos":"Qtd","data_inicio":"Data Início","data_eclosao":"Data Final (Eclosão)","dias_incubacao":"Dias","status":"Status"})
        st.dataframe(df[["ID","Ave","Qtd","Data Início","Data Final (Eclosão)","Dias","Status"]], use_container_width=True)
        if is_master:
            st.markdown("### 🛠️ Ações em Incubações (Master)")
            iid = st.selectbox("ID da Incubação:", df['ID'].tolist(), key="sel_inc_master")
            irow = df[df['ID'] == iid].iloc[0]
            c1, c2 = st.columns(2)
            with c1:
                if st.button("✏️ Editar Incubação"):
                    st.session_state["edit_inc_id"] = iid
            with c2:
                if st.button("❌ Excluir Incubação"):
                    supabase.table("incubacao").delete().eq("id", int(iid)).execute()
                    st.success("Incubação excluída!"); st.rerun()
            if st.session_state.get("edit_inc_id") == iid:
                e1, e2, e3 = st.columns(3)
                with e1: nova_ave = st.selectbox("Ave", ["Codorna","Galinha"], index=["Codorna","Galinha"].index(irow["Ave"]), key="ed_inc_ave")
                with e2: nova_qtd = st.number_input("Qtd Ovos", min_value=1, step=1, value=int(irow["Qtd"]), key="ed_inc_qtd")
                with e3: novo_status = st.selectbox("Status", ["Incubando","Eclodiu","Cancelado"], key="ed_inc_st")
                if st.button("💾 Salvar Alterações Incubação"):
                    supabase.table("incubacao").update({"ave":nova_ave,"qtd_ovos":int(nova_qtd),"status":novo_status}).eq("id", int(iid)).execute()
                    st.session_state.pop("edit_inc_id", None)
                    st.success("Alterado!"); st.rerun()
    else:
        st.info("Nenhuma incubação cadastrada.")

# ==========================================
# ABA: VENDAS
# ==========================================
elif menu == "💰 Vendas":
    st.subheader("Registrar Venda (Baixa Automática no Estoque)")
    res_est = supabase.table("estoque").select("produto, quantidade, preco_unit, unidade").order("produto").execute()
    df_est = pd.DataFrame(res_est.data)
    lista_produtos = df_est['produto'].tolist() if not df_est.empty else []

    col1, col2, col3, col4 = st.columns(4)
    with col1: cliente = st.text_input("Cliente", "Consumidor Final")
    with col2:
        if lista_produtos:
            prod = st.selectbox("Produto (do Estoque)", lista_produtos)
            preco_sugerido = float(df_est.loc[df_est['produto'] == prod, 'preco_unit'].values[0])
            qtd_disponivel = int(df_est.loc[df_est['produto'] == prod, 'quantidade'].values[0])
            st.caption(f"Disponível: **{qtd_disponivel}** {df_est.loc[df_est['produto'] == prod, 'unidade'].values[0]}")
        else:
            prod = st.text_input("Produto", "Ovos de Codorna"); preco_sugerido = 0.0; qtd_disponivel = None
    with col3: qtd = st.number_input("Quantidade", min_value=1, step=1, format="%d")
    with col4: v_unit = st.number_input("Valor Unitário (R$)", min_value=0.0, step=0.5, value=preco_sugerido)
    col5, col6 = st.columns(2)
    with col5: desc = st.number_input("Desconto (R$)", min_value=0.0, step=0.5)
    with col6: tipo = st.selectbox("Pagamento", ["À Vista", "A Prazo"])

    if st.button("Registrar Venda"):
        if qtd <= 0: st.warning("Quantidade inválida.")
        elif lista_produtos and qtd_disponivel is not None and qtd > qtd_disponivel:
            st.error(f"Estoque insuficiente! Disponível: {qtd_disponivel}")
        else:
            total = (int(qtd) * v_unit) - desc
            status = "Pendente" if tipo == "A Prazo" else "Quitado"
            data = datetime.date.today().strftime("%d/%m/%Y")
            supabase.table("vendas").insert({
                "produto": prod, "qtd": int(qtd), "valor_unit": v_unit,
                "desconto": desc, "valor_total": total, "tipo_pagamento": tipo,
                "status_pagamento": status, "cliente": cliente, "data": data
            }).execute()
            if lista_produtos:
                supabase.table("estoque").update({"quantidade": qtd_disponivel - int(qtd)}).eq("produto", prod).execute()
            if tipo == "À Vista":
                registrar_caixa("Entrada", f"Venda à vista: {prod} ({cliente})", total, "Vendas")
            st.success(f"Venda registrada! Total: R$ {total:.2f}")

    st.subheader("Últimas Vendas")
    res_ven = supabase.table("vendas").select("*").order("id", desc=True).execute()
    df_vendas = pd.DataFrame(res_ven.data)
    if not df_vendas.empty:
        df_v = df_vendas.rename(columns={"id":"ID","cliente":"Cliente","produto":"Produto","qtd":"Qtd","valor_unit":"V.Unit","desconto":"Desc","valor_total":"Total","tipo_pagamento":"Pagamento","status_pagamento":"Status","data":"Data"})
        df_v_exib = df_v[df_v['Status'] != 'Cancelada']
        st.dataframe(df_v_exib[["ID","Cliente","Produto","Qtd","V.Unit","Desc","Total","Pagamento","Status","Data"]], use_container_width=True)

        if not df_v_exib.empty:
            st.markdown("### 🛠️ Ações em Vendas")
            vid = st.selectbox("ID da Venda:", df_v_exib['ID'].tolist())
            vrow = df_v_exib[df_v_exib['ID'] == vid].iloc[0]
            c1, c2 = st.columns(2)
            with c1:
                if st.button("💵 Quitar Venda"):
                    if vrow['Status'] != 'Quitado':
                        supabase.table("vendas").update({"status_pagamento":"Quitado"}).eq("id", int(vid)).execute()
                        registrar_caixa("Entrada", f"Quitação venda #{vid} ({vrow['Cliente']})", float(vrow['Total']), "Vendas")
                        st.success("Quitada!"); st.rerun()
                    else:
                        st.info("Esta venda já está quitada.")
            with c2:
                if st.button("❌ Estornar / Cancelar"):
                    if vrow['Status'] != 'Cancelada':
                        supabase.table("vendas").update({"status_pagamento":"Cancelada"}).eq("id", int(vid)).execute()
                        rp = supabase.table("estoque").select("quantidade").eq("produto", vrow['Produto']).execute()
                        if rp.data:
                            supabase.table("estoque").update({"quantidade": rp.data[0]['quantidade'] + int(vrow['Qtd'])}).eq("produto", vrow['Produto']).execute()
                        registrar_caixa("Saida", f"Estorno venda #{vid}", float(vrow['Total']), "Estorno")
                        st.success("Cancelada e estornada!"); st.rerun()

            if is_master:
                st.markdown("### ✏️ Editar / Excluir Venda (Master)")
                ce1, ce2, ce3 = st.columns(3)
                with ce1: novo_cli_v = st.text_input("Cliente", vrow['Cliente'], key="ed_v_cli")
                with ce2: nova_qtd_v = st.number_input("Qtd", min_value=1, step=1, value=int(vrow['Qtd']), key="ed_v_qtd")
                with ce3: novo_tot_v = st.number_input("Total (R$)", min_value=0.0, step=0.5, value=float(vrow['Total']), key="ed_v_tot")
                cb1, cb2 = st.columns(2)
                with cb1:
                    if st.button("💾 Salvar Alterações Venda"):
                        supabase.table("vendas").update({"cliente":novo_cli_v,"qtd":int(nova_qtd_v),"valor_total":novo_tot_v}).eq("id", int(vid)).execute()
                        st.success("Venda alterada!"); st.rerun()
                with cb2:
                    if st.button("🗑️ Excluir Venda Definitivamente"):
                        supabase.table("vendas").delete().eq("id", int(vid)).execute()
                        st.success("Venda excluída!"); st.rerun()

            st.markdown("#### 📄 Recibo PDF (2 Vias)")
            v_pdf = {'data':vrow['Data'],'cliente':vrow['Cliente'],'produto':vrow['Produto'],'qtd':vrow['Qtd'],'valor_unit':vrow['V.Unit'],'desconto':vrow['Desc'],'valor_total':vrow['Total'],'tipo_pagamento':vrow['Pagamento'],'status_pagamento':vrow['Status']}
            st.download_button("⬇️ Baixar Recibo PDF", gerar_pdf_bytes(v_pdf), file_name=f"recibo_{vid}.pdf", mime="application/pdf")
        else:
            st.info("Nenhuma venda ativa no momento.")

# ==========================================
# ABA: ESTOQUE
# ==========================================
elif menu == "📦 Estoque":
    st.subheader("Cadastro e Controle de Estoque")
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1: prod_est = st.text_input("Produto", key="est_prod")
    with col2: cat_est = st.selectbox("Categoria", ["Ovos","Ração","Insumos","Aves","Outros"], key="est_cat")
    with col3: qtd_est = st.number_input("Quantidade", min_value=0, step=1, format="%d", key="est_qtd")
    with col4: preco_est = st.number_input("Preço Unit (R$)", min_value=0.0, step=0.5, key="est_preco")
    with col5: min_est = st.number_input("Estoque Mín.", min_value=0, step=1, format="%d", key="est_min")
    unidade_est = st.selectbox("Unidade", ["Unidade","Dúzia","Bandeja (30)","Kg","Saco"], key="est_unid")

    if st.button("Adicionar ou Atualizar Produto", key="btn_salvar_prod"):
        if not prod_est.strip():
            st.warning("⚠️ Digite o nome do produto antes de salvar.")
        else:
            try:
                supabase.table("estoque").insert({
                    "produto": prod_est.strip(),
                    "categoria": cat_est,
                    "quantidade": int(qtd_est),
                    "preco_unit": float(preco_est),
                    "estoque_min": int(min_est),
                    "unidade": unidade_est
                }).execute()
                st.success(f"✅ Produto '{prod_est}' cadastrado com sucesso!")
            except Exception as e:
                if "duplicate" in str(e).lower() or "unique" in str(e).lower():
                    try:
                        supabase.table("estoque").update({
                            "categoria": cat_est,
                            "quantidade": int(qtd_est),
                            "preco_unit": float(preco_est),
                            "estoque_min": int(min_est),
                            "unidade": unidade_est
                        }).eq("produto", prod_est.strip()).execute()
                        st.success(f"✅ Produto '{prod_est}' atualizado com sucesso!")
                    except Exception as e2:
                        st.error(f"❌ Erro ao atualizar: {e2}")
                else:
                    st.error(f"❌ Erro ao cadastrar produto: {e}")

    if st.button("🔄 Atualizar Lista", key="btn_atualizar_est"):
        st.rerun()

    st.markdown("### ✏️ Editar Estoque na Tabela")
    res_est = supabase.table("estoque").select("*").order("produto").execute()
    df_est = pd.DataFrame(res_est.data)
    if not df_est.empty:
        edited_df = st.data_editor(df_est, num_rows="dynamic", use_container_width=True,
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True, format="%d"),
                "quantidade": st.column_config.NumberColumn("Quantidade", min_value=0, step=1, format="%d"),
                "preco_unit": st.column_config.NumberColumn("Preço Unit (R$)", format="R$ %.2f"),
                "estoque_min": st.column_config.NumberColumn("Estoque Mín.", min_value=0, step=1, format="%d"),
            })
        if st.button("💾 Salvar Alterações", key="btn_salvar_tab"):
            for _, row in edited_df.iterrows():
                if pd.notna(row['id']):
                    supabase.table("estoque").update({
                        "produto": row['produto'], "categoria": row['categoria'],
                        "quantidade": int(row['quantidade']), "preco_unit": float(row['preco_unit']),
                        "estoque_min": int(row['estoque_min']), "unidade": row['unidade']
                    }).eq("id", int(row['id'])).execute()
                else:
                    supabase.table("estoque").insert({
                        "produto": row['produto'], "categoria": row['categoria'],
                        "quantidade": int(row['quantidade']), "preco_unit": float(row['preco_unit']),
                        "estoque_min": int(row['estoque_min']), "unidade": row['unidade']
                    }).execute()
            st.success("✅ Alterações salvas!")
            st.rerun()
        if is_master:
            st.markdown("### 🗑️ Excluir Produto do Estoque (Master)")
            pid_del = st.selectbox("ID do Produto:", df_est['id'].tolist(), key="sel_del_prod")
            if st.button("Excluir Produto", key="btn_del_prod"):
                supabase.table("estoque").delete().eq("id", int(pid_del)).execute()
                st.success("✅ Produto excluído!")
                st.rerun()
    else:
        st.info("Nenhum produto no estoque.")

# ==========================================
# ABA: CAIXA / FINANCEIRO
# ==========================================
elif menu == "💵 Caixa / Financeiro":
    st.subheader("💵 Controle de Caixa e Financeiro")
    res_cfg = supabase.table("configuracoes").select("*").eq("chave", "saldo_inicial").execute()
    saldo_inicial_atual = float(res_cfg.data[0]["valor"]) if res_cfg.data else 0.0

    col_s1, col_s2 = st.columns([3, 1])
    with col_s1: novo_saldo_ini = st.number_input("Saldo Inicial / Valor que já tem em Caixa (R$)", min_value=0.0, step=10.0, value=saldo_inicial_atual)
    with col_s2:
        st.write(""); st.write("")
        if st.button("Atualizar Saldo Inicial"):
            res_upd = supabase.table("configuracoes").update({"valor": str(novo_saldo_ini)}).eq("chave", "saldo_inicial").execute()
            if not res_upd.data:
                supabase.table("configuracoes").insert({"chave": "saldo_inicial", "valor": str(novo_saldo_ini)}).execute()
            st.success("Saldo inicial atualizado!"); st.rerun()

    st.markdown("### ➕ Novo Lançamento Manual")
    col_l1, col_l2, col_l3, col_l4 = st.columns([1, 2, 1, 1])
    with col_l1: tipo_mov = st.selectbox("Tipo", ["Entrada", "Saida"])
    with col_l2: desc_mov = st.text_input("Descrição (ex: Compra de ração, Despesa luz)")
    with col_l3: valor_mov = st.number_input("Valor (R$)", min_value=0.0, step=1.0)
    with col_l4:
        st.write(""); st.write("")
        if st.button("Lançar"):
            if desc_mov and valor_mov > 0:
                registrar_caixa(tipo_mov, desc_mov, valor_mov, "Manual")
                st.success("Lançamento registrado!"); st.rerun()

    res_cx = supabase.table("caixa").select("*").order("id", desc=True).execute()
    df_cx = pd.DataFrame(res_cx.data)
    total_entradas = float(df_cx[df_cx['tipo'] == 'Entrada']['valor'].sum()) if not df_cx.empty else 0.0
    total_saidas = float(df_cx[df_cx['tipo'] == 'Saida']['valor'].sum()) if not df_cx.empty else 0.0
    saldo_atual = saldo_inicial_atual + total_entradas - total_saidas

    c_m1, c_m2, c_m3, c_m4 = st.columns(4)
    c_m1.metric("Saldo Inicial", f"R$ {saldo_inicial_atual:.2f}")
    c_m2.metric("Entradas", f"R$ {total_entradas:.2f}")
    c_m3.metric("Saídas", f"R$ {total_saidas:.2f}")
    c_m4.metric("💰 Saldo Atual em Caixa", f"R$ {saldo_atual:.2f}")

    st.markdown("### 📜 Histórico de Movimentações")
    if not df_cx.empty:
        df_cx_view = df_cx.rename(columns={"id":"ID","tipo":"Tipo","descricao":"Descrição","valor":"Valor (R$)","data":"Data","origem":"Origem"})
        st.dataframe(df_cx_view, use_container_width=True)
        if is_master:
            st.markdown("### 🛠️ Editar / Excluir Lançamento (Master)")
            cxid = st.selectbox("ID do Lançamento:", df_cx['id'].tolist(), key="sel_cx_master")
            cxrow = df_cx[df_cx['id'] == cxid].iloc[0]
            ce1, ce2, ce3 = st.columns(3)
            with ce1: novo_tp = st.selectbox("Tipo", ["Entrada","Saida"], index=["Entrada","Saida"].index(cxrow['tipo']), key="ed_cx_tp")
            with ce2: novo_desc = st.text_input("Descrição", cxrow['descricao'], key="ed_cx_desc")
            with ce3: novo_val = st.number_input("Valor (R$)", min_value=0.0, step=1.0, value=float(cxrow['valor']), key="ed_cx_val")
            cb1, cb2 = st.columns(2)
            with cb1:
                if st.button("💾 Salvar Lançamento"):
                    supabase.table("caixa").update({"tipo":novo_tp,"descricao":novo_desc,"valor":novo_val}).eq("id", int(cxid)).execute()
                    st.success("Lançamento alterado!"); st.rerun()
            with cb2:
                if st.button("🗑️ Excluir Lançamento"):
                    supabase.table("caixa").delete().eq("id", int(cxid)).execute()
                    st.success("Lançamento excluído!"); st.rerun()
    else:
        st.info("Nenhuma movimentação registrada.")

# ==========================================
# ABA: RELATÓRIOS COMPLETOS
# ==========================================
elif menu == "📋 Relatórios Completos":
    st.subheader("📋 Relatório Geral de Cadastros")
    filtro_r, data_ref_r = controle_periodo("rel")

    df_inc = pd.DataFrame(supabase.table("incubacao").select("*").execute().data)
    df_ven = pd.DataFrame(supabase.table("vendas").select("*").execute().data)
    df_est = pd.DataFrame(supabase.table("estoque").select("*").execute().data)
    df_cx  = pd.DataFrame(supabase.table("caixa").select("*").execute().data)

    df_inc_f = filtrar_por_data(df_inc, "data_inicio", filtro_r, data_ref_r)
    df_ven_f = filtrar_por_data(df_ven, "data", filtro_r, data_ref_r)
    df_cx_f  = filtrar_por_data(df_cx, "data", filtro_r, data_ref_r)

    st.caption(f"Período selecionado: **{filtro_r}** — Referência: **{data_ref_r.strftime('%d/%m/%Y')}**")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Incubações", len(df_inc_f))
    c2.metric("Ovos Incubados", int(df_inc_f['qtd_ovos'].sum()) if not df_inc_f.empty else 0)
    c3.metric("Total Vendido (R$)", f"{df_ven_f[df_ven_f['status_pagamento'] != 'Cancelada']['valor_total'].sum():.2f}" if not df_ven_f.empty else "0.00")
    c4.metric("Itens em Estoque", int(df_est['quantidade'].sum()) if not df_est.empty else 0)

    st.markdown("### 🥚 1. Incubações (Data Início x Eclosão)")
    if not df_inc_f.empty:
        df_i = df_inc_f.rename(columns={"id":"ID","ave":"Ave","qtd_ovos":"Qtd","data_inicio":"Data Início","dias_incubacao":"Dias","data_eclosao":"Data Final (Eclosão)","status":"Status"})
        st.dataframe(df_i[["ID","Ave","Qtd","Data Início","Dias","Data Final (Eclosão)","Status"]], use_container_width=True)
    else: st.info("Nenhuma incubação no período selecionado.")

    st.markdown("### 💰 2. Vendas Realizadas")
    if not df_ven_f.empty:
        df_v = df_ven_f.rename(columns={"id":"ID","cliente":"Cliente","produto":"Produto","qtd":"Qtd","valor_unit":"V.Unit","desconto":"Desc","valor_total":"Total","tipo_pagamento":"Pagamento","status_pagamento":"Status","data":"Data"})
        st.dataframe(df_v[["ID","Cliente","Produto","Qtd","V.Unit","Desc","Total","Pagamento","Status","Data"]], use_container_width=True)
    else: st.info("Nenhuma venda no período selecionado.")

    st.markdown("### 📦 3. Estoque de Mercadorias")
    if not df_est.empty: st.dataframe(df_est, use_container_width=True)
    else: st.info("Nenhum item em estoque.")

    st.markdown("### 💵 4. Movimentações do Caixa")
    if not df_cx_f.empty:
        df_c = df_cx_f.rename(columns={"id":"ID","tipo":"Tipo","descricao":"Descrição","valor":"Valor (R$)","data":"Data","origem":"Origem"})
        st.dataframe(df_c, use_container_width=True)
    else: st.info("Nenhuma movimentação no período selecionado.")

# ==========================================
# ABA: BACKUP E RESTAURAÇÃO
# ==========================================
elif menu == "💾 Backup":
    st.subheader("💾 Backup Geral e Restauração")
    if not is_master:
        st.warning("Apenas usuários Master podem realizar backup/restauração.")
    else:
        st.markdown("### 📥 Baixar Backup Geral (Todos os Cadastros)")
        backup_bytes = gerar_backup_json()
        st.download_button(
            label="⬇️ Baixar Backup Completo (.json)",
            data=backup_bytes,
            file_name=f"backup_jj_codornas_{datetime.date.today()}.json",
            mime="application/json"
        )

        st.markdown("---")
        st.markdown("### 📤 Restaurar Backup")
        st.caption("⚠️ Atenção: A restauração substituirá os dados atuais das tabelas pelos dados do arquivo.")
        arquivo_backup = st.file_uploader("Selecione o arquivo de backup (.json)", type=["json"])
        if arquivo_backup is not None:
            if st.button("♻️ Restaurar Backup Agora"):
                try:
                    restaurar_backup_json(arquivo_backup)
                    st.success("Backup restaurado com sucesso! Recarregue a página.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao restaurar backup: {e}")

# ==========================================
# ABA: USUÁRIOS (SÓ MASTER)
# ==========================================
elif menu == "👥 Usuários":
    st.subheader("👥 Gerenciar Usuários")
    if not is_master:
        st.warning("Apenas usuários Master podem gerenciar usuários.")
    else:
        col_u1, col_u2, col_u3 = st.columns(3)
        with col_u1: novo_u = st.text_input("Novo Usuário", key="novo_user_input")
        with col_u2: nova_s = st.text_input("Senha", type="password", key="nova_senha_input")
        with col_u3: novo_t = st.selectbox("Tipo", ["Comum", "Master"], key="novo_tipo_input")
        if st.button("Cadastrar Usuário", key="btn_cad_user"):
            if not novo_u or not novo_s: st.warning("Preencha usuário e senha.")
            else:
                existe = supabase.table("usuarios").select("id").eq("user_nome", novo_u).execute()
                if existe.data: st.warning(f"O usuário '{novo_u}' já está cadastrado.")
                else:
                    supabase.table("usuarios").insert({"user_nome": novo_u, "senha": nova_s, "tipo": novo_t}).execute()
                    st.success(f"Usuário '{novo_u}' cadastrado com sucesso!"); st.rerun()

        res_u = supabase.table("usuarios").select("*").order("id").execute()
        df_u = pd.DataFrame(res_u.data)
        if not df_u.empty:
            st.dataframe(df_u.rename(columns={"id":"ID","user_nome":"Usuário","tipo":"Tipo"})[["ID","Usuário","Tipo"]], use_container_width=True)
            ids_excluir = df_u[df_u['user_nome'] != 'admin']['id'].tolist()
            if ids_excluir:
                uid_del = st.selectbox("Excluir usuário ID:", ids_excluir, key="sel_del_user")
                if st.button("Excluir Usuário", key="btn_del_user"):
                    supabase.table("usuarios").delete().eq("id", int(uid_del)).execute()
                    st.success("Excluído!"); st.rerun()
            else: st.info("Apenas o administrador principal está cadastrado.")
