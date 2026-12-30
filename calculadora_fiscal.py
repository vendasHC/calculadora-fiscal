from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


def r2(valor: Decimal) -> Decimal:
    """Arredonda para 2 casas decimais (padrão financeiro/fiscal)."""
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def r4(valor: Decimal) -> Decimal:
    """Arredonda para 4 casas decimais (padrão para percentuais de MVA)."""
    return valor.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


@dataclass
class ItemFiscalInput:
    valor_produto: Decimal
    frete: Decimal = Decimal("0.00")
    seguro: Decimal = Decimal("0.00")
    outras_despesas: Decimal = Decimal("0.00")
    desconto: Decimal = Decimal("0.00")
    aliq_ipi: Decimal = Decimal("0.00")          # Ex: Decimal("10.00") para 10%
    mva_original: Decimal = Decimal("0.00")      # Ex: Decimal("40.00") para 40%
    aliq_icms_inter: Decimal = Decimal("0.00")   # Ex: Decimal("12.00") para 12%
    aliq_icms_intra: Decimal = Decimal("0.00")   # Ex: Decimal("18.00") para 18%
    operacao_interestadual: bool = True
    usar_mva_ajustada: bool = True               # False para Simples Nacional (remetente)


@dataclass
class ResultadoICMSST:
    base_ipi: Decimal
    valor_ipi: Decimal
    base_icms_proprio: Decimal
    valor_icms_proprio: Decimal
    mva_original: Decimal
    mva_ajustada: Decimal
    mva_aplicada: Decimal
    base_icms_st: Decimal
    valor_icms_st: Decimal


class CalculadoraFiscal:
    @staticmethod
    def calcular_mva_ajustada(
        mva_original_pct: Decimal,
        aliq_inter_pct: Decimal,
        aliq_intra_pct: Decimal,
    ) -> Decimal:
        mva_dec = mva_original_pct / Decimal("100")
        inter_dec = aliq_inter_pct / Decimal("100")
        intra_dec = aliq_intra_pct / Decimal("100")

        if aliq_inter_pct >= aliq_intra_pct:
            return r4(mva_original_pct)

        mva_aj = ((Decimal("1") + mva_dec) * ((Decimal("1") - inter_dec) / (Decimal("1") - intra_dec))) - Decimal("1")
        return r4(mva_aj * Decimal("100"))

    @classmethod
    def calcular(cls, item: ItemFiscalInput) -> ResultadoICMSST:
        # 1. IPI
        base_ipi = r2(item.valor_produto + item.frete + item.seguro + item.outras_despesas)
        valor_ipi = r2(base_ipi * (item.aliq_ipi / Decimal("100")))

        # 2. ICMS Próprio (base sem IPI para revenda/ST)
        base_icms_proprio = r2(
            item.valor_produto + item.frete + item.seguro + item.outras_despesas - item.desconto
        )
        valor_icms_proprio = r2(base_icms_proprio * (item.aliq_icms_inter / Decimal("100")))

        # 3. MVA Original vs Ajustada
        if item.operacao_interestadual and item.usar_mva_ajustada:
            mva_ajustada = cls.calcular_mva_ajustada(
                item.mva_original, item.aliq_icms_inter, item.aliq_icms_intra
            )
            mva_aplicada = mva_ajustada
        else:
            mva_ajustada = r4(item.mva_original)
            mva_aplicada = r4(item.mva_original)

        # 4. Base de Cálculo e Valor do ICMS-ST
        base_calculo_com_ipi = base_icms_proprio + valor_ipi
        base_icms_st = r2(base_calculo_com_ipi * (Decimal("1") + (mva_aplicada / Decimal("100"))))
        icms_st_bruto = r2(base_icms_st * (item.aliq_icms_intra / Decimal("100")))
        valor_icms_st = max(Decimal("0.00"), r2(icms_st_bruto - valor_icms_proprio))

        return ResultadoICMSST(
            base_ipi=base_ipi,
            valor_ipi=valor_ipi,
            base_icms_proprio=base_icms_proprio,
            valor_icms_proprio=valor_icms_proprio,
            mva_original=r4(item.mva_original),
            mva_ajustada=mva_ajustada,
            mva_aplicada=mva_aplicada,
            base_icms_st=base_icms_st,
            valor_icms_st=valor_icms_st,
        )


# --- Exemplo de uso ---
if __name__ == "__main__":
    produto = ItemFiscalInput(
        valor_produto=Decimal("1000.00"),
        frete=Decimal("50.00"),
        aliq_ipi=Decimal("10.00"),
        mva_original=Decimal("40.00"),
        aliq_icms_inter=Decimal("12.00"),
        aliq_icms_intra=Decimal("18.00"),
        operacao_interestadual=True,
        usar_mva_ajustada=True,
    )

    res = CalculadoraFiscal.calcular(produto)
    print(f"Base IPI:         R$ {res.base_ipi}")
    print(f"Valor IPI:        R$ {res.valor_ipi}")
    print(f"Base ICMS Próprio:R$ {res.base_icms_proprio}")
    print(f"ICMS Próprio:     R$ {res.valor_icms_proprio}")
    print(f"MVA Original:     {res.mva_original}%")
    print(f"MVA Ajustada:     {res.mva_ajustada}%")
    print(f"Base ICMS-ST:     R$ {res.base_icms_st}")
    print(f"ICMS-ST a Pagar:  R$ {res.valor_icms_st}")