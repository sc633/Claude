/* Linhas de financiamento da Caixa para comprar imóvel USADO em Sete Lagoas (Sudeste) e as contas.
 * Só regras e matemática, sem tela: a tela está em financiamento.js e os testes em tests/test_financiamento.py.
 * Conferido em 22/12/2026. Ao atualizar, mude os números, CONFERIDO_EM e as FONTES juntos. */
"use strict";
(function (raiz) {
  const CONFERIDO_EM = "22/12/2026";
  const COMPROMETIMENTO = 0.30; // parcela de até ~30% da renda bruta (praxe dos bancos)

  // Taxa nominal ao ano no Sudeste por renda familiar: [renda até, cotista do FGTS, não cotista].
  const TAXAS_MCMV = [
    [2160, 4.25, 4.75], [2850, 4.50, 5.00], [3200, 4.75, 5.25], [3500, 5.00, 5.50],
    [4000, 5.50, 6.00], [5000, 6.50, 7.00], [9600, 7.66, 8.16],
  ];
  const RENDA_FAIXA1 = 3200, RENDA_FAIXA2 = 5000, RENDA_FAIXA3 = 9600;
  // Sete Lagoas: 100 a 300 mil habitantes, Capital Regional. Vale para renda até R$ 5 mil.
  const TETO_FAIXAS_1_2 = 235000, TETO_FAIXA_3 = 400000;
  // Aprovado pelo Conselho do FGTS em 17/12/2026; a data de início ainda não foi confirmada.
  const NOVAS = { tetoFaixas12: 250000, faixa3Ate: 7600, faixa3: [7.00, 7.50], classeMediaAte: 11600, classeMedia: 9.00 };

  // Subsídio para renda até R$ 4 mil: fórmula dos arts. 53 e 54 da IN 48/2022, com os fatores de
  // Minas Gerais e de Capital Regional de 100 a 300 mil habitantes. Imóvel usado recebe metade.
  const SUBSIDIO = { rendaMax: 4000, dMax: 50000, dMin: 1900, rMax: 1750, rMin: 3700, despesaMG: -5.68,
    populacao: 1.05, usado: 0.5, sozinho: 0.3, minimo: 1500, limiteUsado: 49500 };

  function subsidio(p, sozinho = false) {
    const c = SUBSIDIO;
    if (p.renda <= 0 || p.renda > c.rendaMax) return 0;
    const r = Math.min(Math.max(p.renda, c.rMax), c.rMin);
    const b = 2 * c.dMax * (c.dMin / c.dMax - 1) / (c.rMin - c.rMax), a = -b / (2 * (c.rMin - c.rMax));
    const pelaRenda = a * (r - c.rMax) ** 2 + b * (r - c.rMax) + c.dMax;
    const juros = taxaFaixa(p) / 100 / 12;
    const financiavel = 0.25 * p.renda * (1 - Math.pow(1 + juros, -420)) / juros;
    const valorConsiderado = Math.max(1, Math.min(p.valor, 0.675 * tetoFaixas12(p)));
    const demanda = Math.min(10, Math.max(-10, 10 - 40 * (financiavel / valorConsiderado - 0.5)));
    // O fator da área do imóvel só aumenta o valor (até 10%); fica de fora para não prometer a mais.
    const cheio = pelaRenda * (1 + (c.despesaMG + demanda) / 100) * c.populacao;
    if (cheio < c.minimo) return 0;
    return Math.round(Math.min(cheio, c.limiteUsado) * c.usado * (sozinho ? c.sozinho : 1) / 100) * 100;
  }

  const tetoFaixas12 = (p) => (p.novas ? NOVAS.tetoFaixas12 : TETO_FAIXAS_1_2);
  function taxaFaixa(p) {
    const linha = TAXAS_MCMV.find(([ate]) => p.renda <= ate) || TAXAS_MCMV.at(-1);
    if (p.novas && p.renda > RENDA_FAIXA2 && p.renda <= NOVAS.faixa3Ate) return NOVAS.faixa3[p.cotista ? 0 : 1];
    return linha[p.cotista ? 1 : 2];
  }
  // Degraus de renda de uma faixa: [renda acima de, renda até].
  const degraus = (de, ate) => TAXAS_MCMV.map(([r], i) => [i ? TAXAS_MCMV[i - 1][0] : 0, r]).filter(([a, r]) => a >= de && r <= ate);

  const COMUM_MCMV = { nome: "Minha Casa Minha Vida", tipoTaxa: "nominal", cota: { sac: 0.80, price: 0.80 }, semOutroImovel: true, taxa: taxaFaixa };
  const LINHAS = [
    {
      ...COMUM_MCMV, id: "faixa-1", sub: "Faixa 1", rendaMin: 0, rendaMax: RENDA_FAIXA1, teto: tetoFaixas12, comSubsidio: true,
      degraus: degraus(0, RENDA_FAIXA1),
      pontos: ["Tem os menores juros do programa.", "O subsídio é maior quanto menor a renda, e no imóvel usado vale metade."],
    },
    {
      ...COMUM_MCMV, id: "faixa-2", sub: "Faixa 2", rendaMin: RENDA_FAIXA1, rendaMax: RENDA_FAIXA2, teto: tetoFaixas12, comSubsidio: true,
      degraus: degraus(RENDA_FAIXA1, RENDA_FAIXA2),
      pontos: ["O subsídio só vai até R$ 4 mil de renda, e já é pequeno nesta faixa.", "Quem quer um imóvel acima do teto pode tentar a Classe Média, com entrada maior."],
    },
    {
      ...COMUM_MCMV, id: "faixa-3", sub: "Faixa 3", rendaMin: RENDA_FAIXA2, rendaMax: RENDA_FAIXA3, teto: () => TETO_FAIXA_3,
      degraus: [[RENDA_FAIXA2, NOVAS.faixa3Ate], [NOVAS.faixa3Ate, RENDA_FAIXA3]],
      pontos: ["Aprovado em 17/12/2026: juros de 7% com FGTS e 7,5% sem, para renda até R$ 7.600. Ainda não vale; esperado para 2027."],
    },
    {
      id: "classe-media", nome: "Minha Casa Minha Vida", sub: "Classe Média", tipoTaxa: "nominal",
      rendaMin: 0, rendaMax: 13000, cota: { sac: 0.60, price: 0.60 }, semOutroImovel: true,
      teto: () => 600000, degraus: [[0, NOVAS.classeMediaAte], [NOVAS.classeMediaAte, 13000]],
      taxa: (p) => (p.novas && p.renda <= NOVAS.classeMediaAte ? NOVAS.classeMedia : 10.00),
      pontos: ["Imóvel usado no Sudeste financia só 60%: a entrada é o dobro da Faixa 3.", "Ter FGTS não muda os juros, mas o saldo ajuda na entrada.", "Aprovado em 17/12/2026: juros de 9% para renda até R$ 11.600. Ainda não vale; esperado para 2027."],
    },
    {
      id: "pro-cotista", nome: "Pró-Cotista", sub: "Para quem tem FGTS", tipoTaxa: "nominal",
      rendaMin: 0, rendaMax: 12000, cota: { sac: 0.50, price: 0.50 }, semOutroImovel: true, soCotista: true,
      teto: () => 2250000, taxa: () => 8.66, degraus: [[0, 12000]],
      pontos: ["Exige 3 anos ou mais de trabalho com FGTS.", "Para imóvel usado financia só metade, e a renda vai até R$ 12 mil.", "A verba do ano é limitada."],
    },
    {
      id: "sbpe", nome: "SBPE", sub: "Crédito comum, com TR", tipoTaxa: "efetiva",
      rendaMin: 0, rendaMax: Infinity, cota: { sac: 0.80, price: 0.70 },
      teto: () => Infinity, taxa: () => 11.49, degraus: [[0, 10000], [10000, 15000], [15000, 20000]],
      pontos: ["Aceita qualquer renda e quem já tem outro imóvel.", "Os juros vão de 10,99% a cerca de 12% ao ano, conforme a relação com o banco. A conta usa 11,49%.", "Na Price a entrada sobe para 30%."],
    },
  ];
  const faixaDe = (renda) => (renda <= RENDA_FAIXA1 ? "faixa-1" : renda <= RENDA_FAIXA2 ? "faixa-2" : "faixa-3");

  function taxaMensal(anual, tipo) {
    return tipo === "efetiva" ? Math.pow(1 + anual / 100, 1 / 12) - 1 : anual / 100 / 12;
  }

  function parcelas(pv, i, n, sistema) {
    if (pv <= 0) return { primeira: 0, ultima: 0, total: 0 };
    if (sistema === "price") {
      const p = i === 0 ? pv / n : pv * i / (1 - Math.pow(1 + i, -n));
      return { primeira: p, ultima: p, total: p * n };
    }
    const amortizacao = pv / n;
    return { primeira: amortizacao + pv * i, ultima: amortizacao * (1 + i), total: pv + i * pv * (n + 1) / 2 };
  }

  // Maior valor financiável com 1ª parcela dentro do comprometimento de renda.
  function maximoPelaRenda(renda, i, n, sistema) {
    const teto = renda * COMPROMETIMENTO;
    if (sistema === "price") return i === 0 ? teto * n : teto * (1 - Math.pow(1 + i, -n)) / i;
    return teto / (1 / n + i);
  }

  const reais = (v) => "R$ " + Math.round(v).toLocaleString("pt-BR");

  /* p: { valor, renda, entrada, cotista, temImovel, prazo, sistema, novas } */
  function avaliar(linha, p) {
    const taxa = linha.taxa(p), i = taxaMensal(taxa, linha.tipoTaxa), cota = linha.cota[p.sistema], teto = linha.teto(p);
    const impedimentos = [];
    if (p.renda > linha.rendaMax) impedimentos.push(`renda acima de ${reais(linha.rendaMax)}`);
    if (linha.soCotista && !p.cotista) impedimentos.push("exige 3 anos ou mais de FGTS");
    if (linha.semOutroImovel && p.temImovel) impedimentos.push("não aceita quem já tem imóvel ou financiamento");
    const podePerfil = impedimentos.length === 0;
    if (p.valor > teto) impedimentos.push(`imóvel acima do teto de ${reais(teto)}`);

    const ajuda = (valor) => (linha.comSubsidio && podePerfil ? subsidio({ ...p, valor }) : 0);
    const valorSubsidio = impedimentos.length ? 0 : ajuda(p.valor);
    // Arredonda para o centavo: 0,8 em ponto flutuante cobraria R$ 0,00000001 de entrada a mais.
    const entradaMinima = Math.max(0, Math.round((p.valor * (1 - cota) - valorSubsidio) * 100) / 100);
    const entradaUsada = Math.min(Math.max(p.entrada, entradaMinima), p.valor - valorSubsidio);
    const financiado = p.valor - valorSubsidio - entradaUsada;
    const conta = parcelas(financiado, i, p.prazo, p.sistema);
    const faltaEntrada = Math.max(0, entradaMinima - p.entrada);
    const rendaNecessaria = conta.primeira / COMPROMETIMENTO;
    // O subsídio depende do valor do imóvel: refina a partir do teto até o valor parar de mudar.
    const credito = maximoPelaRenda(p.renda, i, p.prazo, p.sistema);
    let pelaRenda = Infinity, pelaEntrada = Infinity;
    for (let volta = 0, valor = teto; volta < 12; volta++) {
      const proprio = p.entrada + ajuda(valor);
      pelaRenda = proprio + credito;
      pelaEntrada = Math.round(proprio / (1 - cota));
      valor = Math.min(teto, pelaRenda, pelaEntrada);
    }
    const compraMaxima = podePerfil ? Math.floor(Math.min(teto, pelaRenda, pelaEntrada) / 1000) * 1000 : 0;
    return {
      id: linha.id, taxa, cota, teto, impedimentos, entradaMinima, entradaUsada, financiado, ...conta,
      subsidio: valorSubsidio, subsidioSozinho: valorSubsidio ? subsidio(p, true) : 0,
      faltaEntrada, rendaNecessaria, faltaRenda: Math.max(0, rendaNecessaria - p.renda), compraMaxima,
      limite: compraMaxima && pelaEntrada < Math.min(teto, pelaRenda) ? "entrada" : pelaRenda < teto ? "renda" : "teto",
      cabe: impedimentos.length === 0 && faltaEntrada === 0 && rendaNecessaria <= p.renda,
    };
  }

  // As que cabem primeiro (menor taxa na frente), depois as que quase cabem, por fim as que não aceitam.
  function comparar(p) {
    const grupo = (r) => (r.cabe ? 0 : r.impedimentos.length ? 2 : 1);
    const doPerfil = LINHAS.filter((l) => !l.id.startsWith("faixa-") || l.id === faixaDe(p.renda));
    return doPerfil.map((l) => avaliar(l, p)).sort((a, b) => grupo(a) - grupo(b) || a.taxa - b.taxa);
  }

  const FONTES = [
    ["Ministério das Cidades: linha financiada do Minha Casa Minha Vida (28/10/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/habitacao/programa-minha-casa-minha-vida/mcmv-fgts"],
    ["Ministério das Cidades: Classe Média (28/10/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/habitacao/programa-minha-casa-minha-vida/minha-casa-minha-vida-classe-media/minha-casa-minha-vida-classe-media-1"],
    ["Instrução Normativa 48/2022: juros por renda e fórmula do subsídio (versão de 08/04/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/institucional/base-juridica/instrucoes-normativas/ate-2022/IN_48_de_19.12.22__compilada_em_09.04.2026_.pdf"],
    ["Instrução Normativa 45: limites para imóvel usado (versão de 10/12/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/institucional/base-juridica/instrucoes-normativas/2025/20261214_INSTRUO_NORMATIVA_N._45_COMPILADA.pdf"],
    ["Conselho do FGTS: novas taxas e tetos aprovados (17/12/2026)", "https://www.gov.br/trabalho-e-emprego/pt-br/noticias-e-conteudo/2026/dezembro/conselho-curador-do-fgts-aprova-reducao-de-juros-e-ampliacao-dos-limites-de-financiamento-do-minha-casa-minha-vida"],
    ["SBPE: N8 Incorporadora, citando a Caixa Notícias de 28/10/2026", "https://n8incorporadora.com/blog/financiamento-imobiliario-2027"],
  ];

  const api = { LINHAS, faixaDe, subsidio, FONTES, CONFERIDO_EM, COMPROMETIMENTO, taxaMensal, parcelas, maximoPelaRenda, avaliar, comparar };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Financiamento = api;
})(typeof window !== "undefined" ? window : globalThis);
