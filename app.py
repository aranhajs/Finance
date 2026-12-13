import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
from deep_translator import GoogleTranslator

# ---------------------------------------------------------
# CONFIGURAÇÃO DA PÁGINA E LOGIN GOOGLE
# ---------------------------------------------------------
EXIGIR_LOGIN_GOOGLE = False

CARTEIRA_PADRAO = [
    {"ticker": "PETR4.SA", "qtd": 100, "preco_medio": 32.50},
    {"ticker": "HGLG11.SA", "qtd": 15, "preco_medio": 158.00},
]

st.set_page_config(
    page_title="Valuation B3 & Carteira - Graham & Bazin",
    page_icon="📈",
    layout="wide",
)

if EXIGIR_LOGIN_GOOGLE:
    is_logged_in = bool(getattr(st.user, "is_logged_in", False))
    if not is_logged_in:
        st.title("🔐 Acesso Restrito - Valuation B3")
        st.markdown("Faça login com sua conta Google para acessar a calculadora e sua carteira.")
        if st.button("Entrar com Google", type="primary"):
            try:
                st.login()
            except Exception as e:
                st.error(
                    "Não foi possível iniciar o login com o Google. "
                    "Verifique as configurações de [auth] e [auth.google] nos Secrets."
                )
                st.caption(f"Detalhe técnico: {e}")
        st.stop()
    else:
        nome_usuario = getattr(st.user, "name", None) or "Usuário Google"
        email_usuario = getattr(st.user, "email", None) or ""
        with st.sidebar:
            st.write(f"👤 **{nome_usuario}**")
            if email_usuario:
                st.caption(email_usuario)
            if st.button("Sair"):
                try:
                    st.logout()
                except Exception as e:
                    st.error(f"Erro ao encerrar sessão: {e}")


def obter_chave_storage() -> str:
    if EXIGIR_LOGIN_GOOGLE and bool(getattr(st.user, "is_logged_in", False)):
        email = (getattr(st.user, "email", None) or "usuario").strip().lower()
        return f"valuation_b3_carteira_{email}"
    return "valuation_b3_carteira_dispositivo"


def salvar_carteira_navegador(carteira: list[dict], chave_storage: str) -> None:
    payload = json.dumps(carteira, ensure_ascii=False)
    chave_js = json.dumps(chave_storage)
    components.html(
        f"""
        <script>
        try {{
            window.localStorage.setItem({chave_js}, {json.dumps(payload)});
        }} catch (e) {{
            console.error("Erro ao salvar carteira no localStorage:", e);
        }}
        </script>
        """,
        height=0,
    )


def sincronizar_carteira_do_navegador(chave_storage: str) -> None:
    """Lê a carteira salva no localStorage do dispositivo atual via query_params uma única vez."""
    if st.session_state.get("_carteira_carregada_chave") == chave_storage:
        return

    raw_param = st.query_params.get("carteira_b64")
    if raw_param:
        try:
            import base64
            decodificado = base64.urlsafe_b64decode(raw_param.encode("ascii")).decode("utf-8")
            dados = json.loads(decodificado)
            if isinstance(dados, list):
                st.session_state.carteira = dados
                st.session_state["_carteira_carregada_chave"] = chave_storage
                return
        except Exception:
            pass

    if "carteira" not in st.session_state:
        st.session_state.carteira = [item.copy() for item in CARTEIRA_PADRAO]

    chave_js = json.dumps(chave_storage)
    padrao_js = json.dumps(json.dumps(st.session_state.carteira, ensure_ascii=False))
    components.html(
        f"""
        <script>
        (function() {{
            const key = {chave_js};
            let stored = null;
            try {{
                stored = window.localStorage.getItem(key);
                if (stored === null) {{
                    stored = {padrao_js};
                    window.localStorage.setItem(key, stored);
                }}
            }} catch (e) {{
                return;
            }}
            const bytes = new TextEncoder().encode(stored);
            let bin = "";
            for (let i = 0; i < bytes.length; i++) {{
                bin += String.fromCharCode(bytes[i]);
            }}
            const b64 = btoa(bin).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
            const url = new URL(window.parent.location.href);
            if (url.searchParams.get("carteira_b64") !== b64) {{
                url.searchParams.set("carteira_b64", b64);
                window.parent.location.replace(url.toString());
            }}
        }})();
        </script>
        """,
        height=0,
    )
    st.session_state["_carteira_carregada_chave"] = chave_storage


# ---------------------------------------------------------
# LISTA DE ATIVOS DA B3 E MAPA DE SEGMENTOS (TOP PLAYERS)
# ---------------------------------------------------------
SEGMENTOS_B3 = {
    "Bancos": [
        "ITUB4.SA", "BBDC4.SA", "BBAS3.SA", "SANB11.SA", "BPAC11.SA",
        "ABCB4.SA", "BMGB4.SA", "BPAN4.SA", "PINE4.SA", "ITUB3.SA",
        "BBDC3.SA", "SANB3.SA", "SANB4.SA",
    ],
    "Holdings Financeiras": ["ITSA4.SA", "ITSA3.SA", "ITUB4.SA", "BBAS3.SA"],
    "Seguros & Previdência": ["BBSE3.SA", "PSSA3.SA", "CXSE3.SA", "IRBR3.SA", "WIZC3.SA", "SULA11.SA"],
    "Serviços Financeiros & Bolsa": ["B3SA3.SA", "CIEL3.SA", "BPAC11.SA", "ITUB4.SA"],
    "Petróleo, Gás & Biocombustíveis": [
        "PETR4.SA", "PRIO3.SA", "VBBR3.SA", "UGPA3.SA", "CSAN3.SA",
        "RECV3.SA", "RRRP3.SA", "RAIZ4.SA", "RAIZ55.SA", "PETR3.SA",
    ],
    "Energia Elétrica": [
        "ELET3.SA", "EQTL3.SA", "EGIE3.SA", "CPFE3.SA", "CMIG4.SA",
        "ENGI11.SA", "TAEE11.SA", "CPLE6.SA", "NEOE3.SA", "ENEV3.SA",
        "ALUP11.SA", "TRPL4.SA", "ELET6.SA", "CMIG3.SA", "CPLE3.SA",
        "CLSC4.SA", "LIGT3.SA",
    ],
    "Saneamento": ["SBSP3.SA", "SAPR11.SA", "CSMG3.SA", "AMBP3.SA"],
    "Mineração & Siderurgia": ["VALE3.SA", "GGBR4.SA", "CSNA3.SA", "CMIN3.SA", "USIM5.SA", "GOAU4.SA", "BRAP4.SA"],
    "Papel, Celulose & Madeira": ["SUZB3.SA", "KLBN11.SA", "RANI3.SA", "DXCO3.SA"],
    "Bens Industriais & Motores": ["WEGE3.SA", "EMBR3.SA", "RAPT4.SA", "POMO4.SA", "MYPK3.SA", "TASA4.SA", "ROMI3.SA", "KEPL3.SA"],
    "Logística, Transportes & Concessões": ["RAIL3.SA", "CCRO3.SA", "RENT3.SA", "ECOR3.SA", "AZUL4.SA", "GOLL4.SA", "LOGG3.SA", "SEQL3.SA"],
    "Telecomunicações & Tecnologia": ["VIVT3.SA", "TIMS3.SA", "TOTS3.SA", "LWSA3.SA", "POSI3.SA", "CASH3.SA", "VLID3.SA"],
    "Varejo & Consumo": [
        "LREN3.SA", "MGLU3.SA", "ASAI3.SA", "CRFB3.SA", "RADL3.SA",
        "PETZ3.SA", "ARZZ3.SA", "ALPA4.SA", "GRND3.SA", "VULC3.SA",
        "CEAB3.SA", "LJQQ3.SA", "AMAR3.SA", "VIIA3.SA", "PCAR3.SA", "SMFT3.SA",
    ],
    "Alimentos, Bebidas & Agro": [
        "ABEV3.SA", "JBSS3.SA", "BRFS3.SA", "MRFG3.SA", "BEEF3.SA",
        "MDIA3.SA", "SMTO3.SA", "SLCE3.SA", "AGRO3.SA", "JALL3.SA",
    ],
    "Saúde & Farmacêutica": ["RDOR3.SA", "HAPV3.SA", "HYPE3.SA", "FLRY3.SA", "ODPV3.SA", "ONCO3.SA", "QUAL3.SA", "BLAU3.SA"],
    "Construção Civil & Shoppings": [
        "MULT3.SA", "IGTI11.SA", "CYRE3.SA", "EZTC3.SA", "MRVE3.SA",
        "DIRR3.SA", "PLPL3.SA", "LAVV3.SA", "TRIS3.SA", "TCSA3.SA",
        "JHSF3.SA", "MELK3.SA",
    ],
    "Química & Petroquímica": ["BRKM5.SA", "UNIP6.SA", "FHER3.SA", "VITT3.SA"],
    "Educação": ["YDUQ3.SA", "COGN3.SA", "ANIM3.SA"],
    "FIIs - Logística & Industrial": [
        "HGLG11.SA", "BTLG11.SA", "XPLG11.SA", "BRCO11.SA", "LVBI11.SA",
        "GGRC11.SA", "HSLG11.SA", "GALG11.SA", "VTLT11.SA", "HLOG11.SA",
    ],
    "FIIs - Papel (CRI / Recebíveis)": [
        "KNIP11.SA", "KNCR11.SA", "CPTS11.SA", "MXRF11.SA", "IRDM11.SA",
        "RECR11.SA", "KNSC11.SA", "MCCI11.SA", "CVBI11.SA", "RBRR11.SA",
        "DEVA11.SA", "HCTR11.SA", "HABT11.SA", "KNHY11.SA", "VCJR11.SA",
        "VGIR11.SA", "AFHI11.SA", "ARRI11.SA", "BARI11.SA", "GCRI11.SA",
        "OUJP11.SA", "PORD11.SA", "RBHY11.SA", "SNCI11.SA", "URPR11.SA",
    ],
    "FIIs - Shoppings & Varejo": ["XPML11.SA", "VISC11.SA", "HGRU11.SA", "TRXF11.SA", "MALL11.SA", "HSML11.SA", "RBVA11.SA", "GARE11.SA", "SPVJ11.SA"],
    "FIIs - Lajes Corporativas & Híbridos": ["KNRI11.SA", "JSRE11.SA", "RBRP11.SA", "RECT11.SA", "TEPP11.SA", "PVBI11.SA", "HGRE11.SA", "SARE11.SA", "ALZR11.SA", "VIUR11.SA"],
    "Fiagros": ["KNCA11.SA", "RZAG11.SA", "VGIA11.SA", "XPCA11.SA", "SNAG11.SA", "BTRA11.SA", "RZTR11.SA"],
    "FIIs - Fundo de Fundos (FOFs)": ["BCFF11.SA", "HFOF11.SA", "KFOF11.SA", "RBRF11.SA", "MGFF11.SA", "BPFF11.SA", "RBFF11.SA", "SNFF11.SA", "BBFO11.SA"],
}

tickers_b3 = sorted(
    set(
        [
            "ABCB4.SA", "ABEV3.SA", "AGRO3.SA", "ALPA4.SA", "ALUP11.SA", "AMAR3.SA",
            "ANIM3.SA", "ARZZ3.SA", "ASAI3.SA", "AZUL4.SA", "B3SA3.SA", "BBAS3.SA",
            "BBDC3.SA", "BBDC4.SA", "BBSE3.SA", "BEEF3.SA", "BLAU3.SA", "BMGB4.SA",
            "BPAC11.SA", "BPAN4.SA", "BRAP4.SA", "BRFS3.SA", "BRKM5.SA", "CASH3.SA",
            "CCRO3.SA", "CEAB3.SA", "CIEL3.SA", "CLSC4.SA", "CMIG3.SA", "CMIG4.SA",
            "CMIN3.SA", "COGN3.SA", "CPFE3.SA", "CPLE3.SA", "CPLE6.SA", "CRFB3.SA",
            "CSAN3.SA", "CSNA3.SA", "CVCB3.SA", "CYRE3.SA", "DXCO3.SA", "ECOR3.SA",
            "EGIE3.SA", "ELET3.SA", "ELET6.SA", "EMBR3.SA", "ENBR3.SA", "ENEV3.SA",
            "ENGI11.SA", "ENJU3.SA", "EQTL3.SA", "EZTC3.SA", "FHER3.SA", "FLRY3.SA",
            "GGBR4.SA", "GOAU4.SA", "GOLL4.SA", "GRND3.SA", "HAPV3.SA", "HYPE3.SA",
            "IGTI11.SA", "IRBR3.SA", "ITSA3.SA", "ITSA4.SA", "ITUB3.SA", "ITUB4.SA",
            "JBSS3.SA", "JHSF3.SA", "JALL3.SA", "KEPL3.SA", "KLBN11.SA", "LAVV3.SA",
            "LIGT3.SA", "LJQQ3.SA", "LOGG3.SA", "LREN3.SA", "LWSA3.SA", "MDIA3.SA",
            "MEAL3.SA", "MELK3.SA", "MGLU3.SA", "MLAS3.SA", "MOAR3.SA", "MRFG3.SA",
            "MRVE3.SA", "MULT3.SA", "MYPK3.SA", "NEOE3.SA", "NTCO3.SA", "ODPV3.SA",
            "ONCO3.SA", "OSFL3.SA", "PCAR3.SA", "PETR3.SA", "PETR4.SA", "PETZ3.SA",
            "PINE4.SA", "PLPL3.SA", "POMO4.SA", "POSI3.SA", "PRIO3.SA", "PRNR3.SA",
            "PSSA3.SA", "QUAL3.SA", "RADL3.SA", "RAIL3.SA", "RAIZ4.SA", "RAIZ55.SA",
            "RANI3.SA", "RAPT4.SA", "RDOR3.SA", "RECV3.SA", "RENT3.SA", "ROMI3.SA",
            "RRRP3.SA", "SANB11.SA", "SANB3.SA", "SANB4.SA", "SBSP3.SA", "SEQL3.SA",
            "SLCE3.SA", "SMTO3.SA", "SULA11.SA", "SUZB3.SA", "TAEE11.SA", "TASA4.SA",
            "TCSA3.SA", "TECN3.SA", "TIMS3.SA", "TOTS3.SA", "TPIS3.SA", "TRIS3.SA",
            "UGPA3.SA", "UNIP6.SA", "USIM5.SA", "VALE3.SA", "VBBR3.SA", "VIIA3.SA",
            "VITT3.SA", "VIVT3.SA", "VLID3.SA", "VULC3.SA", "WEGE3.SA", "WIZC3.SA",
            "YDUQ3.SA",
            "AFHI11.SA", "ALZR11.SA", "ARRI11.SA", "BARI11.SA", "BBFO11.SA", "BBIM11.SA",
            "BCFF11.SA", "BIME11.SA", "BPFF11.SA", "BRCO11.SA", "BTLG11.SA", "BTRA11.SA",
            "BZLI11.SA", "CARE11.SA", "CPTS11.SA", "CVBI11.SA", "CXCE11.SA", "DEVA11.SA",
            "ERCR11.SA", "EXRE11.SA", "FAED11.SA", "FCFL11.SA", "FINC11.SA", "FIIB11.SA",
            "FIIP11.SA", "FISD11.SA", "FLMA11.SA", "FPAB11.SA", "GALG11.SA", "GARE11.SA",
            "GCRI11.SA", "GGRC11.SA", "HABT11.SA", "HCTR11.SA", "HFOF11.SA", "HGLG11.SA",
            "HGRU11.SA", "HLOG11.SA", "HSAF11.SA", "HSLG11.SA", "HSML11.SA", "HTMX11.SA",
            "IRDM11.SA", "JBFO11.SA", "JSRE11.SA", "KFOF11.SA", "KNCA11.SA", "KNCR11.SA",
            "KNHY11.SA", "KNIP11.SA", "KNRE11.SA", "KNRI11.SA", "KNSC11.SA", "MALL11.SA",
            "MCCI11.SA", "MFII11.SA", "MGFF11.SA", "MXRF11.SA", "OUJP11.SA", "PATC11.SA",
            "PORD11.SA", "RBCR11.SA", "RBFF11.SA", "RBHY11.SA", "RBRP11.SA", "RBRR11.SA",
            "RBRX11.SA", "RBVA11.SA", "RECR11.SA", "RECT11.SA", "RZAG11.SA", "RZAK11.SA",
            "RZTR11.SA", "SADI11.SA", "SARE11.SA", "SNCI11.SA", "SNFF11.SA", "SNAG11.SA",
            "SPVJ11.SA", "TEPP11.SA", "TGAR11.SA", "TRXF11.SA", "URPR11.SA", "VCJR11.SA",
            "VGIA11.SA", "VGIR11.SA", "VIUR11.SA", "VISC11.SA", "VTLT11.SA", "XPCA11.SA",
            "XPML11.SA",
        ]
    )
)


# ---------------------------------------------------------
# FUNÇÕES DE DADOS, TRADUÇÃO, FORMATAÇÃO E CÁLCULO
# ---------------------------------------------------------
def fmt_numero(valor, sufixo: str = "", prefixo: str = "", casas: int = 2) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return "N/D"
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return "N/D"
    texto = f"{prefixo}{num:,.{casas}f}{sufixo}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_valor_mercado(valor) -> str:
    if valor is None:
        return "N/D"
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return "N/D"
    if num >= 1e9:
        return f"R$ {fmt_numero(num / 1e9, casas=2)} bi"
    if num >= 1e6:
        return f"R$ {fmt_numero(num / 1e6, casas=2)} mi"
    return f"R$ {fmt_numero(num, casas=2)}"


@st.cache_data(ttl=86400)
def traduzir_para_pt(texto: str) -> str:
    if not texto:
        return ""
    try:
        return GoogleTranslator(source="en", target="pt").translate(texto[:4500])
    except Exception:
        return texto


@st.cache_data(ttl=3600)
def carregar_dados_ativo(ticker: str):
    acao = yf.Ticker(ticker)
    try:
        info = acao.info or {}
    except Exception:
        info = {}
    preco_rapido = None
    try:
        preco_rapido = acao.fast_info.get("lastPrice")
    except Exception:
        preco_rapido = None
    try:
        dividendos = acao.dividends
    except Exception:
        dividendos = None
    return info, preco_rapido, dividendos


def calcular_metricas(ticker: str, taxa_bazin: float, traduzir_texto: bool = True):
    info, preco_rapido, dividendos = carregar_dados_ativo(ticker)
    preco_atual = (
        info.get("currentPrice")
        or info.get("regularMarketPrice")
        or preco_rapido
    )
    if not preco_atual:
        return None

    preco_atual_f = float(preco_atual)

    # Graham
    lpa = info.get("trailingEps")
    vpa = info.get("bookValue")
    graham_valido = (
        lpa is not None
        and vpa is not None
        and isinstance(lpa, (int, float))
        and isinstance(vpa, (int, float))
        and lpa > 0
        and vpa > 0
    )
    preco_graham = ((22.5 * lpa * vpa) ** 0.5) if graham_valido else None
    margem_graham = (
        ((preco_graham - preco_atual_f) / preco_graham) * 100
        if preco_graham
        else None
    )
    aprovado_graham = (preco_atual_f < preco_graham) if preco_graham else False

    # Bazin (últimos 12 meses)
    total_div_12m = 0.0
    if dividendos is not None and not dividendos.empty:
        tz = dividendos.index.tz
        um_ano_atras = (
            pd.Timestamp.now(tz=tz) - pd.DateOffset(years=1)
            if tz
            else pd.Timestamp.now() - pd.DateOffset(years=1)
        )
        divs_12m = dividendos[dividendos.index >= um_ano_atras]
        total_div_12m = float(divs_12m.sum())

    bazin_valido = total_div_12m > 0
    preco_teto_bazin = (total_div_12m / taxa_bazin) if bazin_valido else None
    margem_bazin = (
        ((preco_teto_bazin - preco_atual_f) / preco_teto_bazin) * 100
        if preco_teto_bazin
        else None
    )
    aprovado_bazin = (preco_atual_f < preco_teto_bazin) if preco_teto_bazin else False

    dy_12m = (total_div_12m / preco_atual_f) * 100 if preco_atual_f > 0 else None
    roe_pct = (
        float(info["returnOnEquity"]) * 100
        if info.get("returnOnEquity") is not None
        else None
    )
    margem_liq_pct = (
        float(info["profitMargins"]) * 100
        if info.get("profitMargins") is not None
        else None
    )
    margem_ebitda_pct = (
        float(info["ebitdaMargins"]) * 100
        if info.get("ebitdaMargins") is not None
        else None
    )

    setor_bruto = info.get("sector") or "Não informado"
    subsetor_bruto = info.get("industry") or "Não informado"
    resumo_bruto = info.get("longBusinessSummary") or ""

    if traduzir_texto:
        setor = traduzir_para_pt(setor_bruto) if setor_bruto != "Não informado" else setor_bruto
        subsetor = traduzir_para_pt(subsetor_bruto) if subsetor_bruto != "Não informado" else subsetor_bruto
        resumo = traduzir_para_pt(resumo_bruto) if resumo_bruto else ""
    else:
        setor = setor_bruto
        subsetor = subsetor_bruto
        resumo = resumo_bruto

    return {
        "ticker": ticker,
        "preco_atual": preco_atual_f,
        "nome": info.get("longName") or info.get("shortName") or ticker,
        "setor": setor,
        "subsetor": subsetor,
        "resumo": resumo,
        "valor_mercado": info.get("marketCap"),
        # Graham
        "lpa": lpa,
        "vpa": vpa,
        "graham_valido": graham_valido,
        "preco_graham": preco_graham,
        "margem_graham": margem_graham,
        "aprovado_graham": aprovado_graham,
        # Bazin
        "total_div_12m": total_div_12m,
        "bazin_valido": bazin_valido,
        "preco_teto_bazin": preco_teto_bazin,
        "margem_bazin": margem_bazin,
        "aprovado_bazin": aprovado_bazin,
        # Fundamentos
        "pl": info.get("trailingPE"),
        "pvp": info.get("priceToBook"),
        "dy_12m": dy_12m,
        "roe": roe_pct,
        "margem_liquida": margem_liq_pct,
        "margem_ebitda": margem_ebitda_pct,
        "ev_ebitda": info.get("enterpriseToEbitda"),
        "divida_pl": info.get("debtToEquity"),
        "liquidez_corrente": info.get("currentRatio"),
    }


def buscar_3_maiores_segmento(ticker: str):
    """Retorna o nome do segmento e os 3 maiores concorrentes (excluindo o próprio ativo e classes irmãs)."""
    raiz_ticker = ticker[:4]
    for nome_seg, lista_ativos in SEGMENTOS_B3.items():
        if ticker in lista_ativos:
            pares = []
            raizes_vistas = {raiz_ticker}
            for candidato in lista_ativos:
                raiz_cand = candidato[:4]
                if raiz_cand not in raizes_vistas:
                    pares.append(candidato)
                    raizes_vistas.add(raiz_cand)
                if len(pares) == 3:
                    break
            return nome_seg, pares
    return None, []


# ---------------------------------------------------------
# CABEÇALHO E ABAS PRINCIPAIS
# ---------------------------------------------------------
st.title("📈 Valuation B3: Fórmula de Graham, Bazin & Carteira")
st.markdown("Analise ações e FIIs em tempo real, veja fundamentos, compare pares do setor e gerencie sua carteira.")

taxa_bazin_pct = st.sidebar.slider(
    "Taxa de Retorno Alvo — Bazin (% a.a.)",
    min_value=4.0,
    max_value=12.0,
    value=6.0,
    step=0.5,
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
        index=tickers_b3.index("PETR4.SA") if "PETR4.SA" in tickers_b3 else 0,
    )

    if st.button("Analisar Ativo Selecionado", type="primary"):
        with st.spinner(f"Buscando dados em tempo real para {ticker_selecionado}..."):
            try:
                dados = calcular_metricas(ticker_selecionado, taxa_bazin, traduzir_texto=True)
                if not dados:
                    st.error("Não foi possível obter a cotação atual do ativo. Tente novamente.")
                else:
                    preco_atual = dados["preco_atual"]
                    st.markdown(f"### 🏢 {dados['nome']}")
                    st.caption(
                        f"**Ticker:** {ticker_selecionado} | **Setor:** {dados['setor']} | "
                        f"**Subsetor:** {dados['subsetor']} | **Valor de Mercado:** {fmt_valor_mercado(dados['valor_mercado'])}"
                    )

                    st.metric(
                        label=f"Cotação Atual ({ticker_selecionado})",
                        value=f"R$ {fmt_numero(preco_atual)}",
                    )

                    # FUNDAMENTOS DA EMPRESA
                    st.subheader("📊 Fundamentos da Empresa")
                    f1, f2, f3, f4, f5 = st.columns(5)
                    f1.metric("P/L", fmt_numero(dados["pl"], "x"))
                    f2.metric("P/VP", fmt_numero(dados["pvp"], "x"))
                    f3.metric("DY (12m)", fmt_numero(dados["dy_12m"], "%"))
                    f4.metric("ROE", fmt_numero(dados["roe"], "%"))
                    f5.metric("EV/EBITDA", fmt_numero(dados["ev_ebitda"], "x"))

                    f6, f7, f8, f9 = st.columns(4)
                    f6.metric("Margem Líquida", fmt_numero(dados["margem_liquida"], "%"))
                    f7.metric("Margem EBITDA", fmt_numero(dados["margem_ebitda"], "%"))
                    f8.metric("Dívida / PL", fmt_numero(dados["divida_pl"], "%"))
                    f9.metric("Liquidez Corrente", fmt_numero(dados["liquidez_corrente"]))

                    if dados["resumo"]:
                        with st.expander("📝 Resumo da Empresa"):
                            st.write(dados["resumo"])

                    st.divider()

                    col_g, col_b = st.columns(2)

                    # 1. GRAHAM
                    with col_g:
                        st.subheader("🛡️ Fórmula de Graham")
                        if dados["graham_valido"]:
                            preco_graham = dados["preco_graham"]
                            margem_graham = dados["margem_graham"]
                            st.write(f"**LPA (Lucro por Ação):** R$ {fmt_numero(dados['lpa'])}")
                            st.write(f"**VPA (Valor Patrimonial):** R$ {fmt_numero(dados['vpa'])}")
                            st.metric(
                                "Preço Justo (Graham)",
                                f"R$ {fmt_numero(preco_graham)}",
                                delta=f"{margem_graham:.2f}% de margem",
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
                            st.write(f"**Dividendos (últimos 12m):** R$ {fmt_numero(dados['total_div_12m'])}")
                            st.write(f"**Taxa Alvo Configurada:** {taxa_bazin_pct:.1f}% a.a.")
                            st.metric(
                                "Preço Teto (Bazin)",
                                f"R$ {fmt_numero(preco_teto_bazin)}",
                                delta=f"{margem_bazin:.2f}% de margem",
                            )
                            if dados["aprovado_bazin"]:
                                st.success(f"✅ Abaixo do Preço Teto! Margem de **{margem_bazin:.1f}%**.")
                            else:
                                st.warning(f"⚠️ Acima do Preço Teto de Bazin (-{abs(margem_bazin):.1f}%).")
                        else:
                            st.info("ℹ️ Sem dividendos registrados nos últimos 12 meses.")

                    # 3. COMPARAÇÃO COM AS 3 MAIORES DO MESMO SEGMENTO
                    nome_segmento, pares_segmento = buscar_3_maiores_segmento(ticker_selecionado)
                    if nome_segmento and pares_segmento:
                        st.divider()
                        st.subheader(f"🏆 Comparação com as 3 Maiores do Segmento ({nome_segmento})")

                        lista_comparacao = [dados]
                        for par_ticker in pares_segmento:
                            dados_par = calcular_metricas(par_ticker, taxa_bazin, traduzir_texto=False)
                            if dados_par:
                                lista_comparacao.append(dados_par)

                        linhas_comp = []
                        for item in lista_comparacao:
                            eh_selecionado = item["ticker"] == ticker_selecionado
                            prefixo_ativo = "⭐ " if eh_selecionado else ""
                            linhas_comp.append(
                                {
                                    "Ativo": f"{prefixo_ativo}{item['ticker'].replace('.SA', '')}",
                                    "Empresa": item["nome"],
                                    "Valor de Mercado": fmt_valor_mercado(item["valor_mercado"]),
                                    "Cotação": f"R$ {fmt_numero(item['preco_atual'])}",
                                    "P/L": fmt_numero(item["pl"], "x"),
                                    "P/VP": fmt_numero(item["pvp"], "x"),
                                    "DY (12m)": fmt_numero(item["dy_12m"], "%"),
                                    "ROE": fmt_numero(item["roe"], "%"),
                                    "Preço Graham": f"R$ {fmt_numero(item['preco_graham'])}" if item["preco_graham"] else "N/D",
                                    "Teto Bazin": f"R$ {fmt_numero(item['preco_teto_bazin'])}" if item["preco_teto_bazin"] else "N/D",
                                }
                            )

                        st.dataframe(pd.DataFrame(linhas_comp), width="stretch", hide_index=True)

                    # 4. DIAGNÓSTICO CONSOLIDADO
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
# ABA 2: MINHA CARTEIRA
# =========================================================
with aba_carteira:
    chave_storage = obter_chave_storage()
    sincronizar_carteira_do_navegador(chave_storage)

    st.subheader("💼 Carteira de Investimentos")
    st.caption(
        "Armazenada localmente no navegador deste dispositivo (`localStorage`). "
        "Alterações no computador não afetam o celular."
    )

    if "carteira" not in st.session_state:
        st.session_state.carteira = [item.copy() for item in CARTEIRA_PADRAO]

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
                nova_carteira = st.session_state.carteira + [
                    {
                        "ticker": ticker_carteira,
                        "qtd": int(qtd_carteira),
                        "preco_medio": float(pm_carteira),
                    }
                ]
                st.session_state.carteira = nova_carteira
                salvar_carteira_navegador(nova_carteira, chave_storage)
                st.query_params.pop("carteira_b64", None)
                st.session_state["_carteira_carregada_chave"] = chave_storage
                st.success(f"{ticker_carteira} adicionado à carteira deste dispositivo.")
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

            dados_t = calcular_metricas(t, taxa_bazin, traduzir_texto=False)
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

            linhas.append(
                {
                    "#": idx + 1,
                    "Ativo": t.replace(".SA", ""),
                    "Qtd": qtd,
                    "Preço Médio": f"R$ {fmt_numero(pm)}",
                    "Cotação Atual": f"R$ {fmt_numero(preco_atual)}",
                    "Valor Atual": f"R$ {fmt_numero(atual)}",
                    "Rentabilidade": f"{rent:+.2f}%",
                    "Sinal": status_str,
                }
            )

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Investido", f"R$ {fmt_numero(total_investido)}")
        m2.metric("Patrimônio Atual", f"R$ {fmt_numero(patrimonio_atual)}")
        resultado = patrimonio_atual - total_investido
        rent_total = (resultado / total_investido * 100) if total_investido > 0 else 0.0
        m3.metric("Resultado Total", f"R$ {fmt_numero(resultado)}", delta=f"{rent_total:+.2f}%")

        st.dataframe(pd.DataFrame(linhas), width="stretch", hide_index=True)

        col_rem, col_exp, col_rst = st.columns([2, 1, 1])
        with col_rem:
            opcoes_remocao = [
                f"{i + 1} - {item['ticker']} ({item['qtd']} un)"
                for i, item in enumerate(st.session_state.carteira)
            ]
            item_remover = st.selectbox("Remover ativo da carteira:", opcoes_remocao)
            if st.button("Remover Selecionado"):
                indice = int(item_remover.split(" - ")[0]) - 1
                nova_carteira = [
                    it for i, it in enumerate(st.session_state.carteira) if i != indice
                ]
                st.session_state.carteira = nova_carteira
                salvar_carteira_navegador(nova_carteira, chave_storage)
                st.rerun()
        with col_exp:
            st.write("")
            st.write("")
            st.download_button(
                label="💾 Baixar JSON",
                data=json.dumps(st.session_state.carteira, ensure_ascii=False, indent=2),
                file_name="carteira_dispositivo.json",
                mime="application/json",
            )
        with col_rst:
            st.write("")
            st.write("")
            if st.button("↩️ Padrão"):
                nova_carteira = [item.copy() for item in CARTEIRA_PADRAO]
                st.session_state.carteira = nova_carteira
                salvar_carteira_navegador(nova_carteira, chave_storage)
                st.rerun()
    else:
        st.info("Sua carteira está vazia. Adicione um ativo acima para começar.")
