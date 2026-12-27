/* Regras das abas Leilão, Loteamentos e Na planta. Sem tela: a tela está em novidades.js e os testes
 * em tests/test_novidades.py. */
"use strict";
(function (raiz) {
  const normalizar = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const contem = (texto, termo) => new RegExp(`(^|[^a-z0-9])${termo}([^a-z0-9]|$)`).test(texto);
  const NA_PLANTA = /\bna planta\b|\bem construcao\b|\bem fase de construcao\b|\blancamento\b/;

  // O horário do edital vem sem fuso: é o de Brasília.
  const sessaoDe = (leilao) => new Date(`${leilao.sessao}-03:00`);

  /* "marcado" (ainda dá para participar), "cancelado" (revogado, anulado, suspenso) ou "encerrado". */
  function situacaoLeilao(leilao, agora) {
    if (/revogad|anulad|suspens|cancelad/i.test(leilao.situacao || "")) return "cancelado";
    return sessaoDe(leilao) > agora ? "marcado" : "encerrado";
  }

  function separarLeiloes(lista, agora) {
    const marcados = (lista || []).filter((l) => situacaoLeilao(l, agora) === "marcado");
    return {
      marcados: marcados.sort((a, b) => sessaoDe(a) - sessaoDe(b)),
      passados: (lista || []).filter((l) => !marcados.includes(l)).sort((a, b) => sessaoDe(b) - sessaoDe(a)),
    };
  }

  /* Anúncios do site que citam o empreendimento, do mais barato ao mais caro. */
  function anunciosDe(empreendimento, anuncios, tipos) {
    const termos = empreendimento.termos || [];
    return anuncios
      .filter((a) => tipos.includes(a.tipo) && termos.some((t) => contem(normalizar(`${a.titulo} ${a.bairro}`), t)))
      .sort((a, b) => a.preco - b.preco);
  }

  const anunciosNaPlanta = (anuncios) => anuncios
    .filter((a) => ["casa", "apartamento"].includes(a.tipo) && NA_PLANTA.test(normalizar(a.titulo)))
    .sort((a, b) => a.preco - b.preco);

  const api = { sessaoDe, situacaoLeilao, separarLeiloes, anunciosDe, anunciosNaPlanta };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Novidades = api;
})(typeof window !== "undefined" ? window : globalThis);
