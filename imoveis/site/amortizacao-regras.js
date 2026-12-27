/* Amortização de financiamento: quanto se economiza pagando a mais. Só matemática, sem tela:
 * a tela está em amortizacao.js e os testes em tests/test_amortizacao.py. */
"use strict";
(function (raiz) {
  const CENTAVO = 0.005; // sobra de arredondamento: a dívida está paga

  const parcelaPrice = (saldo, i, meses) => (i === 0 ? saldo / meses : saldo * i / (1 - Math.pow(1 + i, -meses)));

  /* p: { saldo, anual (% nominal), prazo (meses que faltam), sistema, extra, cada, modo }
   * cada: 0 = uma vez, hoje; 1, 12 ou 24 = a cada tantos meses, junto com a parcela.
   * modo: "prazo" mantém o ritmo e acaba antes; "parcela" mantém o prazo e refaz a parcela. */
  function simular(p) {
    if (!(p.saldo > 0) || !(p.prazo > 0)) return null;
    const i = p.anual / 100 / 12;
    const hoje = p.cada === 0 ? Math.min(p.extra, p.saldo) : 0;
    let saldo = p.saldo - hoje, extras = hoje, juros = 0;
    const base = p.modo === "parcela" ? saldo : p.saldo;
    let amortizacaoFixa = base / p.prazo, parcelaFixa = parcelaPrice(base, i, p.prazo);
    const linhas = [];
    for (let mes = 1; mes <= p.prazo && saldo > CENTAVO; mes++) {
      const jurosDoMes = saldo * i;
      const planejada = p.sistema === "price" ? parcelaFixa - jurosDoMes : amortizacaoFixa;
      const amortizacao = mes === p.prazo ? saldo : Math.min(planejada, saldo);
      saldo -= amortizacao;
      const extra = p.cada > 0 && mes % p.cada === 0 ? Math.min(p.extra, saldo) : 0;
      saldo -= extra;
      extras += extra;
      juros += jurosDoMes;
      linhas.push({ mes, juros: jurosDoMes, amortizacao, parcela: jurosDoMes + amortizacao, extra, saldo });
      if (extra && p.modo === "parcela" && mes < p.prazo) {
        amortizacaoFixa = saldo / (p.prazo - mes);
        parcelaFixa = parcelaPrice(saldo, i, p.prazo - mes);
      }
    }
    return {
      meses: linhas.length, juros, extras, total: p.saldo + juros,
      primeira: linhas.length ? linhas[0].parcela : 0, ultima: linhas.length ? linhas.at(-1).parcela : 0, linhas,
    };
  }

  function porAno(linhas) {
    const anos = [];
    for (const l of linhas) {
      const ano = Math.ceil(l.mes / 12), atual = anos[ano - 1] || { ano, parcelas: 0, juros: 0, amortizacao: 0, extra: 0 };
      anos[ano - 1] = {
        ano, parcelas: atual.parcelas + l.parcela, juros: atual.juros + l.juros,
        amortizacao: atual.amortizacao + l.amortizacao, extra: atual.extra + l.extra, saldo: l.saldo,
      };
    }
    return anos;
  }

  const api = { simular, porAno };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Amortizacao = api;
})(typeof window !== "undefined" ? window : globalThis);
