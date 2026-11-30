import streamlit as st
import yfinance as yf
import pandas as pd

# ---------------------------------------------------------
# CONFIGURAÇÃO DA PÁGINA E LOGIN GOOGLE (OPCIONAL PARA TESTE)
# ---------------------------------------------------------
EXIGIR_LOGIN_GOOGLE = True  # Mude para True após configurar .streamlit/secrets.toml [auth]

st.set_page_config(
    page_title="Valuation B3 & Carteira - Graham & Bazin",
    page_icon="📈",
    layout="wide"
)

if EXIGIR_LOGIN_GOOGLE:
    if not getattr(st.user, "is_logged_in", False):
        st.title("🔐 Acesso Restrito - Valuation B3")
        st.markdown("Faça login com sua conta Google para acessar a calculadora e sua carteira.")
        if st.button("Entrar com Google", type="primary"):
            if st.button("Entrar com Google", type="primary"):
            auth_sec = st.secrets.get("auth", {})
            st.write("Chaves em [auth]:", list(auth_sec.keys()) if hasattr(auth_sec, "keys") else type(auth_sec))
            google_sec = auth_sec.get("google", {}) if hasattr(auth_sec, "get") else {}
            st.write("Chaves em [auth.google]:", list(google_sec.keys()) if hasattr(google_sec, "keys") else type(google_sec))
            st.login()
        st.stop()
    else:
        with st.sidebar:
            st.write(f"👤 **{st.user.name}**")
            st.caption(st.user.email)
            if st.button("Sair"):
                st.logout()

# ---------------------------------------------------------
# LISTA DE ATIVOS DA B3 (SEM DUPLICATAS E EM ORDEM ALFABÉTICA)
# ---------------------------------------------------------
tickers_b3 = sorted(set([
    # Ações e Units
    'ABCB4.SA', 'ABEV3.SA', 'AGRO3.SA', 'ALPA4.SA', 'ALUP11.SA', 'AMAR3.SA',
    'ANIM3.SA', 'ARZZ3.SA', 'ASAI3.SA', 'AZUL4.SA', 'B3SA3.SA', 'BBAS3.SA',
    'BBDC3.SA', 'BBDC4.SA', 'BBSE3.SA', 'BEEF3.SA', 'BLAU3.SA', 'BMGB4.SA',
    'BPAC11.SA', 'BPAN4.SA', 'BRAP4.SA', 'BRFS3.SA', 'BRKM5.SA', 'CASH3.SA',
    'CCRO3.SA', 'CEAB3.SA', 'CIEL3.SA', 'CLSC4.SA', 'CMIG3.SA', 'CMIG4.SA',
    'CMIN3.SA', 'COGN3.SA', 'CPFE3.SA', 'CPLE3.SA', 'CPLE6.SA', 'CRFB3.SA',
    'CSAN3.SA', 'CSNA3.SA', 'CVCB3.SA', 'CYRE3.SA', 'DXCO3.SA', 'ECOR3.SA',
    'EGIE3.SA', 'ELET3.SA', 'ELET6.SA', 'EMBR3.SA', 'ENBR3.SA', 'ENEV3.SA',
    'ENGI11.SA', 'ENJU3.SA', 'EQTL3.SA', 'EZTC3.SA', 'FHER3.SA', 'FLRY3.SA',
    'GGBR4.SA', 'GOAU4.SA', 'GOLL4.SA', 'GRND3.SA', 'HAPV3.SA', 'HYPE3.SA',
    'IGTI11.SA', 'IRBR3.SA', 'ITSA3.SA', 'ITSA4.SA', 'ITUB3.SA', 'ITUB4.SA',
    'JBSS3.SA', 'JHSF3.SA', 'JALL3.SA', 'KEPL3.SA', 'KLBN11.SA', 'LAVV3.SA',
    'LIGT3.SA', 'LJQQ3.SA', 'LOGG3.SA', 'LREN3.SA', 'LWSA3.SA', 'MDIA3.SA',
    'MEAL3.SA', 'MELK3.SA', 'MGLU3.SA', 'MLAS3.SA', 'MOAR3.SA', 'MRFG3.SA',
    'MRVE3.SA', 'MULT3.SA', 'MYPK3.SA', 'NEOE3.SA', 'NTCO3.SA', 'ODPV3.SA',
    'ONCO3.SA', 'OSFL3.SA', 'PCAR3.SA', 'PETR3.SA', 'PETR4.SA', 'PETZ3.SA',
    'PINE4.SA', 'PLPL3.SA', 'POMO4.SA', 'POSI3.SA', 'PRIO3.SA', 'PRNR3.SA',
    'PSSA3.SA', 'QUAL3.SA', 'RADL3.SA', 'RAIL3.SA', 'RAIZ4.SA', 'RANI3.SA',
    'RAPT4.SA', 'RDOR3.SA', 'RECV3.SA', 'RENT3.SA', 'ROMI3.SA', 'RRRP3.SA',
    'SANB11.SA', 'SANB3.SA', 'SANB4.SA', 'SBSP3.SA', 'SEQL3.SA', 'SLCE3.SA',
    'SMTO3.SA', 'SULA11.SA', 'SUZB3.SA', 'TAEE11.SA', 'TASA4.SA', 'TCSA3.SA',
    'TECN3.SA', 'TIMS3.SA', 'TOTS3.SA', 'TPIS3.SA', 'TRIS3.SA', 'UGPA3.SA',
    'UNIP6.SA', 'USIM5.SA', 'VALE3.SA', 'VBBR3.SA', 'VIIA3.SA', 'VITT3.SA',
    'VIVT3.SA', 'VLID3.SA', 'VULC3.SA', 'WEGE3.SA', 'WIZC3.SA', 'YDUQ3.SA',
    # FIIs
    'AFHI11.SA', 'ALZR11.SA', 'ARRI11.SA', 'BARI11.SA', 'BBFO11.SA', 'BBIM11.SA',
    'BCFF11.SA', 'BIME11.SA', 'BPFF11.SA', 'BRCO11.SA', 'BTLG11.SA', 'BTRA11.SA',
    'BZLI11.SA', 'CARE11.SA', 'CPTS11.SA', 'CVBI11.SA', 'CXCE11.SA', 'DEVA11.SA',
    'ERCR11.SA', 'EXRE11.SA', 'FAED11.SA', 'FCFL11.SA', 'FINC11.SA', 'FIIB11.SA',
    'FIIP11.SA', 'FISD11.SA', 'FLMA11.SA', 'FPAB11.SA', 'GALG11.SA', 'GARE11.SA',
    'GCRI11.SA', 'GGRC11.SA', 'HABT11.SA', 'HCTR11.SA', 'HFOF11.SA', 'HGLG11.SA',
    'HGRU11.SA', 'HLOG11.SA', 'HSAF11.SA', 'HSLG11.SA', 'HSML11.SA', 'HTMX11.SA',
    'IRDM11.SA', 'JBFO11.SA', 'JSRE11.SA', 'KFOF11.SA', 'KNCA11.SA', 'KNCR11.SA',
    'KNHY11.SA', 'KNIP11.SA', 'KNRE11.SA', 'KNRI11.SA', 'KNSC11.SA', 'MALL11.SA',
    'MCCI11.SA', 'MFII11.SA', 'MGFF11.SA', 'MXRF11.SA', 'OUJP11.SA', 'PATC11.SA',
    'PORD11.SA', 'RBCR11.SA', 'RBFF11.SA', 'RBHY11.SA', 'RBRP11.SA', 'RBRR11.SA',
    'RBRX11.SA', 'RBVA11.SA', 'RECR11.SA', 'RECT11.SA', 'RZAG11.SA', 'RZAK11.SA',
    'RZTR11.SA', 'SADI11.SA', 'SARE11.SA', 'SNCI11.SA', 'SNFF11.SA', 'SNAG11.SA',
    'SPVJ11.SA', 'TEPP11.SA', 'TGAR11.SA', 'TRXF11.SA', 'URPR11.SA', 'VCJR11.SA',
    'VGIA11.SA', 'VGIR11.SA', 'VIUR11.SA', 'VISC11.SA', 'VTLT11.SA', 'XPCA11.SA',
    'XPML11.SA'
]))


# ---------------------------------------------------------
# FUNÇÕES DE DADOS E CÁLCULO
# ---------------------------------------------------------
@st.cache_data(ttl=3600)
def carregar_dados_ativo(ticker: str):
    acao = yf.Ticker(ticker)
    info = acao.info or {}
    preco_rapido = None
    try:
        preco_rapido = acao.fast_info.get("lastPrice")
    except Exception:
        preco_rapido = None
    dividendos = acao.dividends
    return info, preco_rapido, dividendos


def calcular_metricas(ticker: str, taxa_bazin: float):
    info, preco_rapido, dividendos = carregar_dados_ativo(ticker)
    preco_atual = (
        info.get("currentPrice")
        or info.get("regularMarketPrice")
        or preco_rapido
    )
    if not preco_atual:
        return None

    # Graham
    lpa = info.get("trailingEps")
    vpa = info.get("bookValue")
    graham_valido = lpa is not None and vpa is not None and lpa > 0 and vpa > 0
    preco_graham = ((22.5 * lpa * vpa) ** 0.5) if graham_valido else None
    margem_graham = (
        ((preco_graham - preco_atual) / preco_graham) * 100
        if preco_graham else None
    )
    aprovado_graham = (preco_atual < preco_graham) if preco_graham else False

    # Bazin
    total_div_12m = 0.0
    if dividendos is not None and not dividendos.empty:
        tz = dividendos.index.tz
        um_ano_atras = (
            pd.Timestamp.now(tz=tz) - pd.DateOffset(years=1)
            if tz else pd.Timestamp.now() - pd.DateOffset(years=1)
        )
        divs_12m = dividendos[dividendos.index >= um_ano_atras]
        total_div_12m = float(divs_12m.sum())

    bazin_valido = total_div_12m > 0
    preco_teto_bazin = (total_div_12m / taxa_bazin) if bazin_valido else None
    margem_bazin = (
        ((preco_teto_bazin - preco_atual) / preco_teto_bazin) * 100
        if preco_teto_bazin else None
    )
    aprovado_bazin = (preco_atual < preco_teto_bazin) if preco_teto_bazin else False

    return {
        "preco_atual": float(preco_atual),
        "lpa": lpa,
        "vpa": vpa,
        "graham_valido": graham_valido,
        "preco_graham": preco_graham,
        "margem_graham": margem_graham,
        "aprovado_graham": aprovado_graham,
        "total_div_12m": total_div_12m,
        "bazin_valido": bazin_valido,
        "preco_teto_bazin": preco_teto_bazin,
        "margem_bazin": margem_bazin,
        "aprovado_bazin": aprovado_bazin,
    }


# ---------------------------------------------------------
# CABEÇALHO E ABAS PRINCIPAIS
# ---------------------------------------------------------
st.title("📈 Valuation B3: Fórmula de Graham, Bazin & Carteira")
st.markdown("Analise ações e FIIs em tempo real e gerencie sua carteira de investimentos.")

taxa_bazin_pct = st.sidebar.slider(
    "Taxa de Retorno Alvo — Bazin (% a.a.)",
    min_value=4.0, max_value=12.0, value=6.0, step=0.5
)
taxa_bazin = taxa_bazin_pct / 100.0

aba_analise, aba_carteira = st.tabs(["🔎 Análise Individual", "💼 Minha Carteira"])

# =========================================================
# ABA 1: ANÁLISE INDIVIDUAL
# =========================================================
with aba_analise:
    ticker_selecionado = st.selectbox(
        "Selecione o ativo da B3 (ou digite para buscar):",
        tickers_b3,
        index=tickers_b3.index("PETR4.SA") if "PETR4.SA" in tickers_b3 else 0
    )

    if st.button("Analisar Ativo Selecionado", type="primary"):
        with st.spinner(f"Buscando dados em tempo real para {ticker_selecionado}..."):
            try:
                dados = calcular_metricas(ticker_selecionado, taxa_bazin)
                if not dados:
                    st.error("Não foi possível obter a cotação atual do ativo. Tente novamente.")
                else:
                    preco_atual = dados["preco_atual"]
                    st.metric(label=f"Cotação Atual ({ticker_selecionado})", value=f"R$ {preco_atual:.2f}")

                    col_g, col_b = st.columns(2)

                    # 1. GRAHAM
                    with col_g:
                        st.subheader("🛡️ Fórmula de Graham")
                        if dados["graham_valido"]:
                            preco_graham = dados["preco_graham"]
                            margem_graham = dados["margem_graham"]
                            st.write(f"**LPA (Lucro por Ação):** R$ {dados['lpa']:.2f}")
                            st.write(f"**VPA (Valor Patrimonial):** R$ {dados['vpa']:.2f}")
                            st.metric(
                                "Preço Justo (Graham)",
                                f"R$ {preco_graham:.2f}",
                                delta=f"{margem_graham:.2f}% de margem"
                            )
                            if dados["aprovado_graham"]:
                                st.success(f"✅ Desconto de **{margem_graham:.1f}%** segundo Graham.")
                            else:
                                st.warning(f"⚠️ Acima do preço justo (-{abs(margem_graham):.1f}%).")
                        else:
                            st.info("ℹ️ Dados de LPA/VPA indisponíveis (comum em FIIs ou prejuízo).")

                    # 2. BAZIN
                    with col_b:
                        st.subheader("💰 Método de Bazin")
                        if dados["bazin_valido"]:
                            preco_teto_bazin = dados["preco_teto_bazin"]
                            margem_bazin = dados["margem_bazin"]
                            st.write(f"**Dividendos (últimos 12m):** R$ {dados['total_div_12m']:.2f}")
                            st.write(f"**Taxa Alvo Configurada:** {taxa_bazin_pct:.1f}% a.a.")
                            st.metric(
                                "Preço Teto (Bazin)",
                                f"R$ {preco_teto_bazin:.2f}",
                                delta=f"{margem_bazin:.2f}% de margem"
                            )
                            if dados["aprovado_bazin"]:
                                st.success(f"✅ Abaixo do Preço Teto! Margem de **{margem_bazin:.1f}%**.")
                            else:
                                st.warning(f"⚠️ Acima do Preço Teto de Bazin (-{abs(margem_bazin):.1f}%).")
                        else:
                            st.info("ℹ️ Sem dividendos registrados nos últimos 12 meses.")

                    # 3. DIAGNÓSTICO CONSOLIDADO
                    st.divider()
                    st.subheader("🎯 Diagnóstico Consolidado & Dica de Análise")

                    is_fii = ticker_selecionado.endswith("11.SA")
                    graham_valido = dados["graham_valido"]
                    aprovado_graham = dados["aprovado_graham"]
                    margem_graham = dados["margem_graham"] or 0.0
                    bazin_valido = dados["bazin_valido"]
                    aprovado_bazin = dados["aprovado_bazin"]
                    margem_bazin = dados["margem_bazin"] or 0.0

                    if is_fii and not graham_valido:
                        if bazin_valido and aprovado_bazin:
                            st.success(
                                f"🟢 **Oportunidade de Renda (FII):** **{ticker_selecionado}** está abaixo do Preço Teto de Bazin "
                                f"(margem de **{margem_bazin:.1f}%**). **Dica:** Avalie P/VP, vacância e contratos."
                            )
                        elif bazin_valido and not aprovado_bazin:
                            st.warning(
                                f"🟡 **Aguardar / Cautela (FII):** **{ticker_selecionado}** está acima do Preço Teto de Bazin "
                                f"para {taxa_bazin_pct:.1f}% a.a."
                            )
                        else:
                            st.error("🔴 **Sem Dados Suficientes:** Sem histórico de proventos nos últimos 12 meses.")
                    elif graham_valido and bazin_valido:
                        if aprovado_graham and aprovado_bazin:
                            st.success(
                                f"🟢 **Forte Atratividade (Dupla Aprovação):** **{ticker_selecionado}** está abaixo de Graham "
                                f"(**+{margem_graham:.1f}%**) e de Bazin (**+{margem_bazin:.1f}%**)."
                            )
                        elif aprovado_graham and not aprovado_bazin:
                            st.info(
                                f"🔵 **Foco em Crescimento (Graham):** Desconto de **+{margem_graham:.1f}%** em Graham, "
                                f"mas dividendos abaixo da meta de {taxa_bazin_pct:.1f}% a.a."
                            )
                        elif not aprovado_graham and aprovado_bazin:
                            st.info(
                                f"🔵 **Foco em Dividendos (Bazin):** Acima de Graham, mas com margem de **+{margem_bazin:.1f}%** "
                                f"no Preço Teto de Bazin."
                            )
                        else:
                            st.error(
                                f"🔴 **Caro nos Dois Métodos:** **{ticker_selecionado}** está acima de Graham e de Bazin."
                            )
                    elif graham_valido and not bazin_valido:
                        if aprovado_graham:
                            st.info(
                                f"🔵 **Desconto Patrimonial:** Desconto de **{margem_graham:.1f}%** em Graham sem dividendos recentes."
                            )
                        else:
                            st.warning("🟡 **Cautela:** Sem dividendos recentes e cotação acima do preço justo de Graham.")
                    else:
                        st.error("🔴 **Alerta Fundamentalista:** LPA indisponível/negativo e sem dividendos recentes.")

                    st.caption(
                        "⚠️ *Ferramenta educacional baseada em dados públicos passados. Não é recomendação de investimento.*"
                    )

            except Exception as e:
                st.error(f"Erro ao processar o ativo: {e}")

# =========================================================
# ABA 2: MINHA CARTEIRA (ESTILO INVESTIDOR 10)
# =========================================================
with aba_carteira:
    st.subheader("💼 Carteira de Investimentos")
    st.caption("Adicione ou remova ativos para acompanhar patrimônio, preço médio e status em Graham/Bazin.")

    if "carteira" not in st.session_state:
        st.session_state.carteira = [
            {"ticker": "PETR4.SA", "qtd": 100, "preco_medio": 32.50},
            {"ticker": "HGLG11.SA", "qtd": 15, "preco_medio": 158.00},
        ]

    with st.expander("➕ Adicionar Ativo à Carteira", expanded=True):
        c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
        with c1:
            ticker_carteira = st.selectbox("Ativo:", tickers_b3, key="select_carteira")
        with c2:
            qtd_carteira = st.number_input("Quantidade", min_value=1, step=1, value=10, key="qtd_carteira")
        with c3:
            pm_carteira = st.number_input("Preço Médio (R$)", min_value=0.01, step=0.10, value=20.00, key="pm_carteira")
        with c4:
            st.write("")
            st.write("")
            if st.button("Adicionar", type="primary"):
                st.session_state.carteira.append({
                    "ticker": ticker_carteira,
                    "qtd": int(qtd_carteira),
                    "preco_medio": float(pm_carteira),
                })
                st.success(f"{ticker_carteira} adicionado à carteira.")
                st.rerun()

    if st.session_state.carteira:
        linhas = []
        total_investido = 0.0
        patrimonio_atual = 0.0

        for idx, item in enumerate(st.session_state.carteira):
            t = item["ticker"]
            qtd = item["qtd"]
            pm = item["preco_medio"]
            investido = qtd * pm
            total_investido += investido

            dados_t = calcular_metricas(t, taxa_bazin)
            preco_atual = dados_t["preco_atual"] if dados_t else pm
            atual = qtd * preco_atual
            patrimonio_atual += atual
            lucro = atual - investido
            rent = (lucro / investido) * 100 if investido > 0 else 0.0

            status_list = []
            if dados_t and dados_t["aprovado_graham"]:
                status_list.append("Graham OK")
            if dados_t and dados_t["aprovado_bazin"]:
                status_list.append("Bazin OK")
            status_str = " | ".join(status_list) if status_list else "Aguardar / Checar"

            linhas.append({
                "#": idx + 1,
                "Ativo": t.replace(".SA", ""),
                "Qtd": qtd,
                "Preço Médio": f"R$ {pm:.2f}",
                "Cotação Atual": f"R$ {preco_atual:.2f}",
                "Valor Atual": f"R$ {atual:.2f}",
                "Rentabilidade": f"{rent:+.2f}%",
                "Sinal": status_str,
            })

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Investido", f"R$ {total_investido:.2f}")
        m2.metric("Patrimônio Atual", f"R$ {patrimonio_atual:.2f}")
        resultado = patrimonio_atual - total_investido
        rent_total = (resultado / total_investido * 100) if total_investido > 0 else 0.0
        m3.metric("Resultado Total", f"R$ {resultado:+.2f}", delta=f"{rent_total:+.2f}%")

        st.dataframe(pd.DataFrame(linhas), use_container_width=True, hide_index=True)

        # Remover item
        if len(st.session_state.carteira) > 0:
            opcoes_remocao = [
                f"{i + 1} - {item['ticker']} ({item['qtd']} un)"
                for i, item in enumerate(st.session_state.carteira)
            ]
            item_remover = st.selectbox("Remover ativo da carteira:", opcoes_remocao)
            if st.button("Remover Selecionado"):
                indice = int(item_remover.split(" - ")[0]) - 1
                st.session_state.carteira.pop(indice)
                st.rerun()
    else:
        st.info("Sua carteira está vazia. Adicione um ativo acima para começar.")
