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
  const RENDA_FAIXA2 = 5000, RENDA_FAIXA3 = 9600;
  // Sete Lagoas: 100 a 300 mil habitantes, Capital Regional. Vale para renda até R$ 5 mil.
  const TETO_FAIXAS_1_2 = 235000, TETO_FAIXA_3 = 400000;
  // Aprovado pelo Conselho do FGTS em 17/12/2026; a data de início ainda não foi confirmada.
  const NOVAS = { tetoFaixas12: 250000, faixa3Ate: 7600, faixa3: [7.00, 7.50], classeMediaAte: 11600, classeMedia: 9.00 };

  const LINHAS = [
    {
      id: "mcmv", nome: "Minha Casa Minha Vida", sub: "Faixas 1, 2 e 3", tipoTaxa: "nominal",
      rendaMax: RENDA_FAIXA3, cota: { sac: 0.80, price: 0.80 }, semOutroImovel: true, resumoTaxa: "4,25% a 8,16%",
      teto: (p) => (p.renda > RENDA_FAIXA2 ? TETO_FAIXA_3 : p.novas ? NOVAS.tetoFaixas12 : TETO_FAIXAS_1_2),
      taxa(p) {
        const linha = TAXAS_MCMV.find(([ate]) => p.renda <= ate);
        if (!linha) return TAXAS_MCMV.at(-1)[2];
        if (p.novas && p.renda > RENDA_FAIXA2 && p.renda <= NOVAS.faixa3Ate) return NOVAS.faixa3[p.cotista ? 0 : 1];
        return linha[p.cotista ? 1 : 2];
      },
      paraQuem: "Renda familiar até R$ 9.600, sem outro imóvel nem financiamento habitacional ativo.",
      detalhe: "Imóvel de até R$ 400 mil; com renda até R$ 5 mil, até R$ 235 mil em Sete Lagoas. Renda até R$ 4 mil pode ter subsídio, menor no usado.",
    },
    {
      id: "classe-media", nome: "Minha Casa Minha Vida", sub: "Classe Média", tipoTaxa: "nominal",
      rendaMax: 13000, cota: { sac: 0.60, price: 0.60 }, semOutroImovel: true, resumoTaxa: "10%",
      teto: () => 600000,
      taxa: (p) => (p.novas && p.renda <= NOVAS.classeMediaAte ? NOVAS.classeMedia : 10.00),
      paraQuem: "Renda familiar até R$ 13 mil, sem outro imóvel nem financiamento habitacional ativo.",
      detalhe: "Imóvel de até R$ 600 mil. Usado no Sudeste financia só 60%: a entrada é de 40%.",
    },
    {
      id: "pro-cotista", nome: "Pró-Cotista", sub: "FGTS", tipoTaxa: "nominal",
      rendaMax: 12000, cota: { sac: 0.50, price: 0.50 }, semOutroImovel: true, soCotista: true, resumoTaxa: "8,66%",
      teto: () => 2250000, taxa: () => 8.66,
      paraQuem: "Quem tem 3 anos ou mais de FGTS e, para imóvel usado, renda familiar até R$ 12 mil.",
      detalhe: "Usado financia só 50%. A verba do ano é limitada.",
    },
    {
      id: "sbpe", nome: "SBPE", sub: "Crédito comum, com TR", tipoTaxa: "efetiva",
      rendaMax: Infinity, cota: { sac: 0.80, price: 0.70 }, resumoTaxa: "10,99% a 12%", oficial: false,
      teto: () => Infinity, taxa: () => 11.49,
      paraQuem: "Qualquer renda, mesmo quem já tem outro imóvel.",
      detalhe: "Entrada de 20% no SAC ou 30% na Price. A taxa cai com conta e salário na Caixa.",
    },
  ];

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

    // Arredonda para o centavo: 0,8 em ponto flutuante cobraria R$ 0,00000001 de entrada a mais.
    const entradaMinima = Math.round(p.valor * (1 - cota) * 100) / 100;
    const entradaUsada = Math.min(Math.max(p.entrada, entradaMinima), p.valor);
    const financiado = p.valor - entradaUsada;
    const conta = parcelas(financiado, i, p.prazo, p.sistema);
    const faltaEntrada = Math.max(0, entradaMinima - p.entrada);
    const rendaNecessaria = conta.primeira / COMPROMETIMENTO;
    const pelaRenda = p.entrada + maximoPelaRenda(p.renda, i, p.prazo, p.sistema);
    const pelaEntrada = Math.round(p.entrada / (1 - cota));
    const compraMaxima = podePerfil ? Math.floor(Math.min(teto, pelaRenda, pelaEntrada) / 1000) * 1000 : 0;
    return {
      id: linha.id, taxa, cota, teto, impedimentos, entradaMinima, entradaUsada, financiado, ...conta,
      faltaEntrada, rendaNecessaria, faltaRenda: Math.max(0, rendaNecessaria - p.renda), compraMaxima,
      limite: compraMaxima && pelaEntrada < Math.min(teto, pelaRenda) ? "entrada" : pelaRenda < teto ? "renda" : "teto",
      cabe: impedimentos.length === 0 && faltaEntrada === 0 && rendaNecessaria <= p.renda,
    };
  }

  // As que cabem primeiro (menor taxa na frente), depois as que quase cabem, por fim as que não aceitam.
  function comparar(p) {
    const grupo = (r) => (r.cabe ? 0 : r.impedimentos.length ? 2 : 1);
    return LINHAS.map((l) => avaliar(l, p)).sort((a, b) => grupo(a) - grupo(b) || a.taxa - b.taxa);
  }

  const FONTES = [
    ["Ministério das Cidades: linha financiada do Minha Casa Minha Vida (28/10/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/habitacao/programa-minha-casa-minha-vida/mcmv-fgts"],
    ["Ministério das Cidades: Classe Média (28/10/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/habitacao/programa-minha-casa-minha-vida/minha-casa-minha-vida-classe-media/minha-casa-minha-vida-classe-media-1"],
    ["Instrução Normativa 45: limites para imóvel usado (versão de 10/12/2026)", "https://www.gov.br/cidades/pt-br/acesso-a-informacao/institucional/base-juridica/instrucoes-normativas/2025/20261214_INSTRUO_NORMATIVA_N._45_COMPILADA.pdf"],
    ["Conselho do FGTS: novas taxas e tetos aprovados (17/12/2026)", "https://www.gov.br/trabalho-e-emprego/pt-br/noticias-e-conteudo/2026/dezembro/conselho-curador-do-fgts-aprova-reducao-de-juros-e-ampliacao-dos-limites-de-financiamento-do-minha-casa-minha-vida"],
    ["SBPE: N8 Incorporadora, citando a Caixa Notícias de 28/10/2026", "https://n8incorporadora.com/blog/financiamento-imobiliario-2027"],
  ];

  const api = { LINHAS, FONTES, CONFERIDO_EM, COMPROMETIMENTO, taxaMensal, parcelas, maximoPelaRenda, avaliar, comparar };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Financiamento = api;
})(typeof window !== "undefined" ? window : globalThis);
