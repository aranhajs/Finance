import pandas as pd
import streamlit as st
import yfinance as yf
from deep_translator import GoogleTranslator

# ---------------------------------------------------------
# CONFIGURAÇÃO DA PÁGINA E LOGIN GOOGLE
# ---------------------------------------------------------
EXIGIR_LOGIN_GOOGLE = True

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

# ---------------------------------------------------------
# LISTA DE ATIVOS DA B3 E MAPA DE SEGMENTOS (TOP PLAYERS)
# ---------------------------------------------------------
SEGMENTOS_B3 = {
    "Bancos": ["ITUB4.SA", "BBDC4.SA", "BBAS3.SA", "SANB11.SA", "BPAC11.SA", "ABCB4.SA", "BMGB4.SA", "BPAN4.SA", "PINE4.SA", "ITUB3.SA", "BBDC3.SA", "SANB3.SA", "SANB4.SA"],
    "Holdings Financeiras": ["ITSA4.SA", "ITSA3.SA", "ITUB4.SA", "BBAS3.SA"],
    "Seguros & Previdência": ["BBSE3.SA", "PSSA3.SA", "CXSE3.SA", "IRBR3.SA", "WIZC3.SA", "SULA11.SA"],
    "Serviços Financeiros & Bolsa": ["B3SA3.SA", "CIEL3.SA", "BPAC11.SA", "ITUB4.SA"],
    "Petróleo, Gás & Biocombustíveis": ["PETR4.SA", "PRIO3.SA", "VBBR3.SA", "UGPA3.SA", "CSAN3.SA", "RECV3.SA", "RRRP3.SA", "RAIZ4.SA", "RAIZ55.SA", "PETR3.SA"],
    "Energia Elétrica": ["ELET3.SA", "EQTL3.SA", "EGIE3.SA", "CPFE3.SA", "CMIG4.SA", "ENGI11.SA", "TAEE11.SA", "CPLE6.SA", "NEOE3.SA", "ENEV3.SA", "ALUP11.SA", "TRPL4.SA", "ELET6.SA", "CMIG3.SA", "CPLE3.SA", "CLSC4.SA", "LIGT3.SA"],
    "Saneamento": ["SBSP3.SA", "SAPR11.SA", "CSMG3.SA", "AMBP3.SA"],
    "Mineração & Siderurgia": ["VALE3.SA", "GGBR4.SA", "CSNA3.SA", "CMIN3.SA", "USIM5.SA", "GOAU4.SA", "BRAP4.SA"],
    "Papel, Celulose & Madeira": ["SUZB3.SA", "KLBN11.SA", "RANI3.SA", "DXCO3.SA"],
    "Bens Industriais & Motores": ["WEGE3.SA", "EMBR3.SA", "RAPT4.SA", "POMO4.SA", "MYPK3.SA", "TASA4.SA", "ROMI3.SA", "KEPL3.SA"],
    "Logística, Transportes & Concessões": ["RAIL3.SA", "CCRO3.SA", "RENT3.SA", "ECOR3.SA", "AZUL4.SA", "GOLL4.SA", "LOGG3.SA", "SEQL3.SA"],
    "Telecomunicações & Tecnologia": ["VIVT3.SA", "TIMS3.SA", "TOTS3.SA", "LWSA3.SA", "POSI3.SA", "CASH3.SA", "VLID3.SA"],
    "Varejo & Consumo": ["LREN3.SA", "MGLU3.SA", "ASAI3.SA", "CRFB3.SA", "RADL3.SA", "PETZ3.SA", "ARZZ3.SA", "ALPA4.SA", "GRND3.SA", "VULC3.SA", "CEAB3.SA", "LJQQ3.SA", "AMAR3.SA", "VIIA3.SA", "PCAR3.SA", "SMFT3.SA"],
    "Alimentos, Bebidas & Agro": ["ABEV3.SA", "JBSS3.SA", "BRFS3.SA", "MRFG3.SA", "BEEF3.SA", "MDIA3.SA", "SMTO3.SA", "SLCE3.SA", "AGRO3.SA", "JALL3.SA"],
    "Saúde & Farmacêutica": ["RDOR3.SA", "HAPV3.SA", "HYPE3.SA", "FLRY3.SA", "ODPV3.SA", "ONCO3.SA", "QUAL3.SA", "BLAU3.SA"],
    "Construção Civil & Shoppings": ["MULT3.SA", "IGTI11.SA", "CYRE3.SA", "EZTC3.SA", "MRVE3.SA", "DIRR3.SA", "PLPL3.SA", "LAVV3.SA", "TRIS3.SA", "TCSA3.SA", "JHSF3.SA", "MELK3.SA"],
    "Química & Petroquímica": ["BRKM5.SA", "UNIP6.SA", "FHER3.SA", "VITT3.SA"],
    "Educação": ["YDUQ3.SA", "COGN3.SA", "ANIM3.SA"],
    "FIIs - Logística & Industrial": ["HGLG11.SA", "BTLG11.SA", "XPLG11.SA", "BRCO11.SA", "LVBI11.SA", "GGRC11.SA", "HSLG11.SA", "GALG11.SA", "VTLT11.SA", "HLOG11.SA"],
    "FIIs - Papel (CRI / Recebíveis)": ["KNIP11.SA", "KNCR11.SA", "CPTS11.SA", "MXRF11.SA", "IRDM11.SA", "RECR11.SA", "KNSC11.SA", "MCCI11.SA", "CVBI11.SA", "RBRR11.SA", "DEVA11.SA", "HCTR11.SA", "HABT11.SA", "KNHY11.SA", "VCJR11.SA", "VGIR11.SA", "AFHI11.SA", "ARRI11.SA", "BARI11.SA", "GCRI11.SA", "OUJP11.SA", "PORD11.SA", "RBHY11.SA", "SNCI11.SA", "URPR11.SA"],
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
            "VGIA11.SA", "VGIR11.SA", "VIUR11.SA",
