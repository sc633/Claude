/* Telas das abas Leilão, Loteamentos e Na planta. As regras ficam em novidades-regras.js.
 * Usa $, esc e brl do index.html. */
"use strict";
const Nov = window.Novidades;
const NOV_DIA = new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", day: "2-digit", month: "2-digit", year: "numeric" });
const NOV_HORA = new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", hour: "2-digit", minute: "2-digit" });
const novQuando = (d) => `${NOV_DIA.format(d)} às ${NOV_HORA.format(d)}`;
const novLink = (url, nome) => `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(nome)}</a>`;
const novPrimeira = (t) => String(t).charAt(0).toUpperCase() + String(t).slice(1);
// Os editais vêm EM MAIÚSCULAS.
const novFrase = (t) => novPrimeira(String(t || "").toLowerCase().replace(/sete lagoas(\/mg)?/g, "Sete Lagoas"));
const novOrgao = (nome) => (/^munic[ií]pio de sete lagoas$/i.test(nome) ? "Prefeitura de Sete Lagoas" : novFrase(nome));

function cartaoLeilao(l) {
  const situacao = Nov.situacaoLeilao(l, new Date());
  const rotulo = { marcado: "Marcado", cancelado: l.situacao, encerrado: "Já aconteceu" }[situacao];
  return `<article class="fin-linha ${situacao === "marcado" ? "sim" : "nao"}">
    <header><h3>${esc(novQuando(Nov.sessaoDe(l)))}<small>Leilão ${esc(l.numero)}, ${esc(novOrgao(l.orgao))}</small></h3></header>
    <div class="fin-situacao">${esc(rotulo)}</div>
    <p>${esc(novFrase(l.objeto))}</p>
    <p class="nov-links">${novLink(l.edital, "Ver o edital")}${l.lances ? novLink(l.lances, "Site dos lances") : ""}</p>
  </article>`;
}

function desenharLeiloes() {
  const leiloes = dados.leiloes || {};
  const { marcados, passados } = Nov.separarLeiloes(leiloes.lista, new Date());
  const conferido = leiloes.conferido_em ? novQuando(new Date(leiloes.conferido_em)) : "";
  const vigia = !conferido ? "A primeira conferência ainda não foi feita." : leiloes.erro
    ? `O portal do governo não respondeu na última tentativa. Conferido pela última vez em ${conferido}.`
    : `Conferido em ${conferido}.`;
  $("leilaoAgora").innerHTML = marcados.length ? marcados.map(cartaoLeilao).join("")
    : `<div class="fin-linha"><h3>Nenhum leilão marcado</h3><p>Quando a prefeitura publicar o próximo, ele aparece aqui e um aviso surge no topo do site.</p></div>`;
  $("leilaoVigia").textContent = vigia;
  $("leilaoPassados").innerHTML = passados.map(cartaoLeilao).join("");
  $("leilaoPassadosBloco").hidden = !passados.length;
  $("pontoLeilao").hidden = !marcados.length;
  $("faixaLeilao").hidden = !marcados.length;
  if (marcados.length) $("faixaLeilaoTexto").textContent = `Leilão de terrenos da prefeitura em ${novQuando(Nov.sessaoDe(marcados[0]))}`;
}

function precoHoje(e, tipos) {
  const achados = Nov.anunciosDe(e, dados.anuncios, tipos);
  if (!achados.length) return "";
  const de = brl.format(achados[0].preco), ate = brl.format(achados.at(-1).preco);
  const faixa = de === ate ? `por ${de}` : `de ${de} a ${ate}`;
  const quantos = achados.length === 1 ? "1 anúncio" : `${achados.length} anúncios`;
  return `<div class="nov-hoje"><strong>${quantos} no site, ${faixa}</strong>${novLink(achados[0].url, "Ver o mais barato")}</div>`;
}

function cartaoEmpreendimento(e, tipos) {
  const campos = [["Tamanho", e.tamanho], ["Onde", e.local], ["Pagamento", e.pagamento], e.entrega ? ["Entrega", e.entrega] : ["Situação", e.situacao]];
  return `<article class="fin-linha">
    <header><h3>${esc(e.nome)}<small>${esc(e.tipo)}. Empresa: ${esc(e.empresa)}</small></h3></header>
    <div class="nov-preco">${esc(novPrimeira(e.preco))}</div>
    <dl>${campos.map(([n, v]) => `<div><dt>${n}</dt><dd>${esc(novPrimeira(v))}</dd></div>`).join("")}</dl>
    ${precoHoje(e, tipos)}
    ${e.obs ? `<p class="nota">${esc(e.obs)}</p>` : ""}
    <p class="nov-links">${e.fontes.map(([nome, url]) => novLink(url, nome)).join("")}</p>
  </article>`;
}

function desenharEmpreendimentos() {
  const vazio = `<p>A lista chega na próxima atualização do site.</p>`;
  const data = dados.conferidos_em ? NOV_DIA.format(new Date(`${dados.conferidos_em}T12:00:00-03:00`)) : "";
  for (const el of document.querySelectorAll("[data-nov-conferido]")) el.textContent = data ? `Dados das empresas conferidos em ${data}. ` : "";
  $("lotLista").innerHTML = (dados.loteamentos || []).map((e) => cartaoEmpreendimento(e, ["terreno"])).join("") || vazio;
  $("plantaLista").innerHTML = (dados.na_planta || []).map((e) => cartaoEmpreendimento(e, ["casa", "apartamento"])).join("") || vazio;
  const anuncios = Nov.anunciosNaPlanta(dados.anuncios);
  $("plantaAnunciosBloco").hidden = !anuncios.length;
  $("plantaAnuncios").innerHTML = anuncios.map((a) => `<li>${novLink(a.url, a.titulo)}<span>${esc([brl.format(a.preco), a.bairro].filter(Boolean).join(", "))}</span></li>`).join("");
}

function desenharNovidades() {
  desenharLeiloes();
  desenharEmpreendimentos();
}
