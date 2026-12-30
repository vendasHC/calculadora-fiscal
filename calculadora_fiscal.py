from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


def r2(valor: Decimal) -> Decimal:
    """Arredonda para 2 casas decimais (padrão financeiro/fiscal)."""
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def r4(valor: Decimal) -> Decimal:
    """Arredonda para 4 casas decimais (percentuais de MVA/alíquotas)."""
    return valor.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


@dataclass
class ItemFiscalInput:
    valor_produto: Decimal
    frete: Decimal = Decimal("0.00")
    seguro: Decimal = Decimal("0.00")
    outras_despesas: Decimal = Decimal("0.00")
    desconto: Decimal = Decimal("0.00")
    aliq_ipi: Decimal = Decimal("0.00")              # Ex.: Decimal("10.00") para 10%
    mva_original: Decimal = Decimal("0.00")          # Ex.: Decimal("40.00") para 40%
    aliq_icms_inter: Decimal = Decimal("0.00")       # Ex.: Decimal("12.00") para 12%
    aliq_icms_intra: Decimal = Decimal("0.00")       # Ex.: Decimal("18.00") para 18%
    aliq_fcp: Decimal = Decimal("0.00")              # Ex.: Decimal("2.00") para 2%
    operacao_interestadual: bool = True
    usar_mva_ajustada: bool = True                   # False para Simples Nacional ou interna
    incluir_ipi_na_base_st: bool = True              # False para consumidor final / exceções


@dataclass
class ResultadoICMSST:
    base_ipi: Decimal
    valor_ipi: Decimal
    aliq_icms_proprio_aplicada: Decimal
    base_icms_proprio: Decimal
    valor_icms_proprio: Decimal
    mva_original: Decimal
    mva_ajustada: Decimal
    mva_aplicada: Decimal
    base_icms_st: Decimal
    valor_icms_st_sem_fcp: Decimal
    valor_fcp_st: Decimal
    valor_icms_st: Decimal


class CalculadoraFiscal:
    @staticmethod
    def calcular_mva_ajustada(
        mva_original_pct: Decimal,
        aliq_inter_pct: Decimal,
        aliq_intra_pct: Decimal,
    ) -> Decimal:
        if aliq_inter_pct >= aliq_intra_pct:
            return r4(mva_original_pct)

        mva_dec = mva_original_pct / Decimal("100")
        inter_dec = aliq_inter_pct / Decimal("100")
        intra_dec = aliq_intra_pct / Decimal("100")

        denom = Decimal("1") - intra_dec
        if denom <= Decimal("0"):
            return r4(mva_original_pct)

        mva_aj = ((Decimal("1") + mva_dec) * ((Decimal("1") - inter_dec) / denom)) - Decimal("1")
        return r4(mva_aj * Decimal("100"))

    @classmethod
    def calcular(cls, item: ItemFiscalInput) -> ResultadoICMSST:
        # 1. IPI
        base_ipi = r2(
            max(Decimal("0.00"), item.valor_produto + item.frete + item.seguro + item.outras_despesas)
        )
        valor_ipi = r2(base_ipi * (item.aliq_ipi / Decimal("100")))

        # 2. ICMS Próprio (respeita operação interna vs interestadual)
        aliq_icms_proprio = (
            item.aliq_icms_inter if item.operacao_interestadual else item.aliq_icms_intra
        )
        base_icms_proprio = r2(
            max(
                Decimal("0.00"),
                item.valor_produto + item.frete + item.seguro + item.outras_despesas - item.desconto,
            )
        )
        valor_icms_proprio = r2(base_icms_proprio * (aliq_icms_proprio / Decimal("100")))

        # 3. MVA Original vs Ajustada
        mva_orig = r4(item.mva_original)
        if item.operacao_interestadual and item.usar_mva_ajustada:
            mva_ajustada = cls.calcular_mva_ajustada(
                mva_orig, item.aliq_icms_inter, item.aliq_icms_intra
            )
            mva_aplicada = mva_ajustada
        else:
            mva_ajustada = mva_orig
            mva_aplicada = mva_orig

        # 4. Base de Cálculo do ICMS-ST
        ipi_na_base = valor_ipi if item.incluir_ipi_na_base_st else Decimal("0.00")
        base_calculo_st_inicial = base_icms_proprio + ipi_na_base
        base_icms_st = r2(base_calculo_st_inicial * (Decimal("1") + (mva_aplicada / Decimal("100"))))

        # 5. ICMS-ST e FCP-ST
        icms_st_bruto = r2(base_icms_st * (item.aliq_icms_intra / Decimal("100")))
        valor_icms_st_sem_fcp = max(Decimal("0.00"), r2(icms_st_bruto - valor_icms_proprio))

        valor_fcp_st = r2(base_icms_st * (item.aliq_fcp / Decimal("100")))
        valor_icms_st = r2(valor_icms_st_sem_fcp + valor_fcp_st)

        return ResultadoICMSST(
            base_ipi=base_ipi,
            valor_ipi=valor_ipi,
            aliq_icms_proprio_aplicada=r4(aliq_icms_proprio),
            base_icms_proprio=base_icms_proprio,
            valor_icms_proprio=valor_icms_proprio,
            mva_original=mva_orig,
            mva_ajustada=mva_ajustada,
            mva_aplicada=mva_aplicada,
            base_icms_st=base_icms_st,
            valor_icms_st_sem_fcp=valor_icms_st_sem_fcp,
            valor_fcp_st=valor_fcp_st,
            valor_icms_st=valor_icms_st,
        )
