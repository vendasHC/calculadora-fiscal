import io
from decimal import Decimal
import pandas as pd
import streamlit as st

from calculadora_fiscal import CalculadoraFiscal, ItemFiscalInput

st.set_page_config(
    page_title="Calculadora Fiscal | MVA, IPI e ICMS-ST",
    page_icon="📊",
    layout="wide",
)


def to_decimal(valor) -> Decimal:
    """Converte entrada numérica/texto com segurança para Decimal."""
    if pd.isna(valor) or valor == "":
        return Decimal("0.00")
    return Decimal(str(valor).replace(",", "."))


def gerar_modelo_excel() -> bytes:
    """Gera uma planilha modelo em memória para preenchimento em lote."""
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
                "operacao_interestadual": True,
                "usar_mva_ajustada": True,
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
                "operacao_interestadual": False,
                "usar_mva_ajustada": False,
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


# --- Cabeçalho ---
st.title("📊 Calculadora Fiscal Corporativa")
st.caption("Cálculo preciso de IPI, MVA (Original e Ajustada) e ICMS-ST usando aritmética Decimal.")

aba_unit, aba_lote = st.tabs(["🧮 Simulação Unitária", "📂 Cálculo em Lote (Excel / CSV)"])

# ==============================================================================
# ABA 1: SIMULAÇÃO UNITÁRIA
# ==============================================================================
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

        st.divider()
        st.subheader("Alíquotas e Parâmetros Fiscais")

        a1, a2 = st.columns(2)
        with a1:
            aliq_ipi = st.number_input("Alíquota IPI (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5, format="%.2f")
            mva_original = st.number_input("MVA Original (%)", min_value=0.0, max_value=500.0, value=40.0, step=1.0, format="%.2f")
        with a2:
            aliq_inter = st.number_input("Alíquota ICMS Interestadual/Próprio (%)", min_value=0.0, max_value=100.0, value=12.0, step=1.0, format="%.2f")
            aliq_intra = st.number_input("Alíquota ICMS Interna Destino (%)", min_value=0.0, max_value=100.0, value=18.0, step=1.0, format="%.2f")

        f1, f2 = st.columns(2)
        with f1:
            op_interestadual = st.toggle("Operação Interestadual", value=True)
        with f2:
            usar_mva_aj = st.toggle(
                "Aplicar MVA Ajustada",
                value=True,
                help="Desmarque caso o remetente seja optante pelo Simples Nacional ou a operação seja interna.",
            )

    # Execução do motor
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
        operacao_interestadual=op_interestadual,
        usar_mva_ajustada=usar_mva_aj,
    )
    res = CalculadoraFiscal.calcular(item_input)

    with col_dir:
        st.subheader("Resultado do Cálculo")

        m1, m2 = st.columns(2)
        m1.metric("ICMS-ST a Recolher", f"R$ {res.valor_icms_st:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        m2.metric("Valor do IPI", f"R$ {res.valor_ipi:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

        m3, m4 = st.columns(2)
        m3.metric("MVA Aplicada", f"{res.mva_aplicada:.4f}%", delta=f"Orig: {res.mva_original:.2f}%", delta_color="off")
        m4.metric("ICMS Próprio", f"R$ {res.valor_icms_proprio:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

        st.markdown("#### Memória de Cálculo")
        df_memoria = pd.DataFrame(
            [
                ("Base de Cálculo IPI", f"R$ {res.base_ipi:.2f}"),
                ("Valor do IPI", f"R$ {res.valor_ipi:.2f}"),
                ("Base ICMS Próprio", f"R$ {res.base_icms_proprio:.2f}"),
                ("Valor ICMS Próprio", f"R$ {res.valor_icms_proprio:.2f}"),
                ("MVA Original", f"{res.mva_original:.4f}%"),
                ("MVA Ajustada", f"{res.mva_ajustada:.4f}%"),
                ("MVA Aplicada", f"{res.mva_aplicada:.4f}%"),
                ("Base de Cálculo ICMS-ST", f"R$ {res.base_icms_st:.2f}"),
                ("Valor ICMS-ST a Recolher", f"R$ {res.valor_icms_st:.2f}"),
            ],
            columns=["Componente", "Valor"],
        )
        st.dataframe(df_memoria, use_container_width=True, hide_index=True)

# ==============================================================================
# ABA 2: CÁLCULO EM LOTE
# ==============================================================================
with aba_lote:
    st.subheader("Processamento em Lote")
    st.write("Baixe a planilha modelo, preencha com os itens da sua nota ou tabela de preços e faça o upload para calcular todos de uma vez.")

    st.download_button(
        label="⬇️ Baixar Planilha Modelo (.xlsx)",
        data=gerar_modelo_excel(),
        file_name="modelo_calculo_icms_st.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    arquivo = st.file_uploader("Enviar planilha (.xlsx ou .csv)", type=["xlsx", "csv"])

    if arquivo is not None:
        try:
            df_in = pd.read_csv(arquivo) if arquivo.name.endswith(".csv") else pd.read_excel(arquivo)
            colunas_obrigatorias = {"valor_produto", "aliq_ipi", "mva_original", "aliq_icms_inter", "aliq_icms_intra"}
            faltantes = colunas_obrigatorias - set(df_in.columns)

            if faltantes:
                st.error(f"Colunas obrigatórias ausentes na planilha: {', '.join(sorted(faltantes))}")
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
                        operacao_interestadual=bool(row.get("operacao_interestadual", True)),
                        usar_mva_ajustada=bool(row.get("usar_mva_ajustada", True)),
                    )
                    r = CalculadoraFiscal.calcular(item)
                    resultados.append(
                        {
                            "base_ipi": float(r.base_ipi),
                            "valor_ipi": float(r.valor_ipi),
                            "base_icms_proprio": float(r.base_icms_proprio),
                            "valor_icms_proprio": float(r.valor_icms_proprio),
                            "mva_ajustada_%": float(r.mva_ajustada),
                            "mva_aplicada_%": float(r.mva_aplicada),
                            "base_icms_st": float(r.base_icms_st),
                            "valor_icms_st": float(r.valor_icms_st),
                        }
                    )

                df_out = pd.concat([df_in.reset_index(drop=True), pd.DataFrame(resultados)], axis=1)

                # Resumo consolidado do lote
                t1, t2, t3 = st.columns(3)
                t1.metric("Itens Processados", len(df_out))
                t2.metric("Total IPI", f"R$ {df_out['valor_ipi'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
                t3.metric("Total ICMS-ST", f"R$ {df_out['valor_icms_st'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

                st.dataframe(df_out, use_container_width=True, hide_index=True)

                st.download_button(
                    label="📥 Exportar Resultados (.xlsx)",
                    data=exportar_excel(df_out),
                    file_name="resultado_icms_st.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
        except Exception as e:
            st.error(f"Erro ao processar o arquivo: {e}")