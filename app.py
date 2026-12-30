import io
from decimal import Decimal, InvalidOperation
import pandas as pd
import streamlit as st

from calculadora_fiscal import CalculadoraFiscal, ItemFiscalInput

st.set_page_config(
    page_title="Calculadora Fiscal | MVA, IPI e ICMS-ST",
    page_icon="📊",
    layout="wide",
)


def fmt_brl(valor: Decimal | float) -> str:
    v = float(valor)
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def to_decimal(valor, padrao: str = "0.00") -> Decimal:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return Decimal(padrao)
    texto = str(valor).strip()
    if texto == "" or texto.lower() in {"nan", "none", "null"}:
        return Decimal(padrao)
    texto = texto.replace("R$", "").replace(" ", "")
    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")
    try:
        return Decimal(texto)
    except InvalidOperation:
        return Decimal(padrao)


def to_bool(valor, padrao: bool = True) -> bool:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return padrao
    if isinstance(valor, bool):
        return valor
    texto = str(valor).strip().lower()
    if texto in {"true", "1", "sim", "s", "yes", "y", "verdadeiro"}:
        return True
    if texto in {"false", "0", "nao", "não", "n", "no", "falso"}:
        return False
    return padrao


def gerar_modelo_excel() -> bytes:
    df_modelo = pd.DataFrame(
        [
            {
                "codigo_produto": "PROD-001",
                "valor_produto": 1000.00,
                "frete": 50.00,
                "seguro": 0.00,
                "outras_despesas": 0.00,
                "desconto": 0.00,
                "aliq_ipi": 10.00,
                "mva_original": 40.00,
                "aliq_icms_inter": 12.00,
                "aliq_icms_intra": 18.00,
                "aliq_fcp": 0.00,
                "operacao_interestadual": True,
                "usar_mva_ajustada": True,
                "incluir_ipi_na_base_st": True,
            },
            {
                "codigo_produto": "PROD-002",
                "valor_produto": 500.00,
                "frete": 0.00,
                "seguro": 0.00,
                "outras_despesas": 0.00,
                "desconto": 20.00,
                "aliq_ipi": 5.00,
                "mva_original": 35.00,
                "aliq_icms_inter": 18.00,
                "aliq_icms_intra": 18.00,
                "aliq_fcp": 2.00,
                "operacao_interestadual": False,
                "usar_mva_ajustada": False,
                "incluir_ipi_na_base_st": True,
            },
        ]
    )
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_modelo.to_excel(writer, index=False, sheet_name="Itens")
    return buffer.getvalue()


def exportar_excel(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Resultado_ICMS_ST")
    return buffer.getvalue()


st.title("📊 Calculadora Fiscal Corporativa")
st.caption("Cálculo de IPI, MVA (Original e Ajustada), FCP e ICMS-ST com aritmética Decimal.")

aba_unit, aba_lote = st.tabs(["🧮 Simulação Unitária", "📂 Cálculo em Lote (Excel / CSV)"])

with aba_unit:
    col_esq, col_dir = st.columns([1.2, 1], gap="large")

    with col_esq:
        st.subheader("Dados da Operação")
        c1, c2 = st.columns(2)
        with c1:
            valor_produto = st.number_input("Valor do Produto (R$)", min_value=0.0, value=1000.0, step=10.0, format="%.2f")
            frete = st.number_input("Frete (R$)", min_value=0.0, value=50.0, step=5.0, format="%.2f")
            seguro = st.number_input("Seguro (R$)", min_value=0.0, value=0.0, step=5.0, format="%.2f")
        with c2:
            outras_despesas = st.number_input("Outras Despesas (R$)", min_value=0.0, value=0.0, step=5.0, format="%.2f")
            desconto = st.number_input("Desconto Incondicional (R$)", min_value=0.0, value=0.0, step=5.0, format="%.2f")
            aliq_fcp = st.number_input("Alíquota FCP (%)", min_value=0.0, max_value=20.0, value=0.0, step=0.5, format="%.2f")

        st.divider()
        st.subheader("Alíquotas e Parâmetros Fiscais")
        a1, a2 = st.columns(2)
        with a1:
            aliq_ipi = st.number_input("Alíquota IPI (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5, format="%.2f")
            mva_original = st.number_input("MVA Original (%)", min_value=0.0, max_value=500.0, value=40.0, step=1.0, format="%.2f")
        with a2:
            aliq_inter = st.number_input("Alíquota ICMS Interestadual (%)", min_value=0.0, max_value=100.0, value=12.0, step=1.0, format="%.2f")
            aliq_intra = st.number_input("Alíquota ICMS Interna Destino (%)", min_value=0.0, max_value=100.0, value=18.0, step=1.0, format="%.2f")

        f1, f2, f3 = st.columns(3)
        with f1:
            op_interestadual = st.toggle("Operação Interestadual", value=True)
        with f2:
            usar_mva_aj = st.toggle("Aplicar MVA Ajustada", value=True)
        with f3:
            incluir_ipi_st = st.toggle("IPI na Base do ST", value=True)

    item_input = ItemFiscalInput(
        valor_produto=to_decimal(valor_produto),
        frete=to_decimal(frete),
        seguro=to_decimal(seguro),
        outras_despesas=to_decimal(outras_despesas),
        desconto=to_decimal(desconto),
        aliq_ipi=to_decimal(aliq_ipi),
        mva_original=to_decimal(mva_original),
        aliq_icms_inter=to_decimal(aliq_inter),
        aliq_icms_intra=to_decimal(aliq_intra),
        aliq_fcp=to_decimal(aliq_fcp),
        operacao_interestadual=op_interestadual,
        usar_mva_ajustada=usar_mva_aj,
        incluir_ipi_na_base_st=incluir_ipi_st,
    )
    res = CalculadoraFiscal.calcular(item_input)

    with col_dir:
        st.subheader("Resultado do Cálculo")
        m1, m2 = st.columns(2)
        m1.metric("ICMS-ST Total (c/ FCP)", fmt_brl(res.valor_icms_st))
        m2.metric("Valor do IPI", fmt_brl(res.valor_ipi))

        m3, m4 = st.columns(2)
        m3.metric("MVA Aplicada", f"{res.mva_aplicada:.4f}%", delta=f"Orig: {res.mva_original:.2f}%", delta_color="off")
        m4.metric("ICMS Próprio", fmt_brl(res.valor_icms_proprio))

        st.markdown("#### Memória de Cálculo")
        df_memoria = pd.DataFrame(
            [
                ("Base de Cálculo IPI", fmt_brl(res.base_ipi)),
                ("Valor do IPI", fmt_brl(res.valor_ipi)),
                ("Alíquota ICMS Próprio Aplicada", f"{res.aliq_icms_proprio_aplicada:.2f}%"),
                ("Base ICMS Próprio", fmt_brl(res.base_icms_proprio)),
                ("Valor ICMS Próprio", fmt_brl(res.valor_icms_proprio)),
                ("MVA Original", f"{res.mva_original:.4f}%"),
                ("MVA Ajustada", f"{res.mva_ajustada:.4f}%"),
                ("MVA Aplicada", f"{res.mva_aplicada:.4f}%"),
                ("Base de Cálculo ICMS-ST", fmt_brl(res.base_icms_st)),
                ("ICMS-ST (sem FCP)", fmt_brl(res.valor_icms_st_sem_fcp)),
                ("FCP-ST", fmt_brl(res.valor_fcp_st)),
                ("ICMS-ST Total a Recolher", fmt_brl(res.valor_icms_st)),
            ],
            columns=["Componente", "Valor"],
        )
        st.dataframe(df_memoria, use_container_width=True, hide_index=True)

with aba_lote:
    st.subheader("Processamento em Lote")
    st.download_button(
        label="⬇️ Baixar Planilha Modelo (.xlsx)",
        data=gerar_modelo_excel(),
        file_name="modelo_calculo_icms_st.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    arquivo = st.file_uploader("Enviar planilha (.xlsx ou .csv)", type=["xlsx", "csv"])
    if arquivo is not None:
        try:
            df_in = pd.read_csv(arquivo) if arquivo.name.lower().endswith(".csv") else pd.read_excel(arquivo)
            colunas_obrigatorias = {"valor_produto", "aliq_ipi", "mva_original", "aliq_icms_inter", "aliq_icms_intra"}
            faltantes = colunas_obrigatorias - set(df_in.columns)
            if faltantes:
                st.error(f"Colunas obrigatórias ausentes: {', '.join(sorted(faltantes))}")
            else:
                resultados = []
                for _, row in df_in.iterrows():
                    item = ItemFiscalInput(
                        valor_produto=to_decimal(row.get("valor_produto", 0)),
                        frete=to_decimal(row.get("frete", 0)),
                        seguro=to_decimal(row.get("seguro", 0)),
                        outras_despesas=to_decimal(row.get("outras_despesas", 0)),
                        desconto=to_decimal(row.get("desconto", 0)),
                        aliq_ipi=to_decimal(row.get("aliq_ipi", 0)),
                        mva_original=to_decimal(row.get("mva_original", 0)),
                        aliq_icms_inter=to_decimal(row.get("aliq_icms_inter", 0)),
                        aliq_icms_intra=to_decimal(row.get("aliq_icms_intra", 0)),
                        aliq_fcp=to_decimal(row.get("aliq_fcp", 0)),
                        operacao_interestadual=to_bool(row.get("operacao_interestadual", True), True),
                        usar_mva_ajustada=to_bool(row.get("usar_mva_ajustada", True), True),
                        incluir_ipi_na_base_st=to_bool(row.get("incluir_ipi_na_base_st", True), True),
                    )
                    r = CalculadoraFiscal.calcular(item)
                    resultados.append(
                        {
                            "base_ipi": float(r.base_ipi),
                            "valor_ipi": float(r.valor_ipi),
                            "aliq_icms_proprio_%": float(r.aliq_icms_proprio_aplicada),
                            "base_icms_proprio": float(r.base_icms_proprio),
                            "valor_icms_proprio": float(r.valor_icms_proprio),
                            "mva_ajustada_%": float(r.mva_ajustada),
                            "mva_aplicada_%": float(r.mva_aplicada),
                            "base_icms_st": float(r.base_icms_st),
                            "valor_fcp_st": float(r.valor_fcp_st),
                            "valor_icms_st": float(r.valor_icms_st),
                        }
                    )

                df_out = pd.concat([df_in.reset_index(drop=True), pd.DataFrame(resultados)], axis=1)
                t1, t2, t3 = st.columns(3)
                t1.metric("Itens Processados", len(df_out))
                t2.metric("Total IPI", fmt_brl(df_out["valor_ipi"].sum()))
                t3.metric("Total ICMS-ST", fmt_brl(df_out["valor_icms_st"].sum()))

                st.dataframe(df_out, use_container_width=True, hide_index=True)
                st.download_button(
                    label="📥 Exportar Resultados (.xlsx)",
                    data=exportar_excel(df_out),
                    file_name="resultado_icms_st.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
        except Exception as e:
            st.error(f"Erro ao processar o arquivo: {e}")
