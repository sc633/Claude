/* Aba Financiamento: simulador que compara as linhas da Caixa. As contas ficam em financiamento-regras.js.
 * Usa $, brl, esc, curto, guardado, guardar e K definidos no index.html. */
"use strict";
const Fin = window.Financiamento;
const FIN_PADRAO = { valor: 320000, renda: 8000, entrada: 64000, cotista: "nao", temImovel: "nao", prazo: "360", sistema: "sac", novas: false };
const FIN_CAMPOS_REAIS = ["finValor", "finRenda", "finEntrada"];
const pct = (v) => v.toLocaleString("pt-BR", { maximumFractionDigits: 2 }) + "%";

// "320.000" e "320000,00" valem 320000: o ponto separa milhar e a vírgula, centavos.
const lerReais = (id) => Number($(id).value.split(",")[0].replace(/\D/g, "")) || 0;
function formatarReais(campo) {
  const depois = campo.value.slice(campo.selectionEnd).replace(/\D/g, "").length;
  const digitos = campo.value.split(",")[0].replace(/\D/g, "").slice(0, 8);
  const novo = digitos ? Number(digitos).toLocaleString("pt-BR") : "";
  let pos = novo.length;
  for (let faltam = depois; faltam > 0 && pos > 0; pos--) if (/\d/.test(novo[pos - 1])) faltam--;
  campo.value = novo;
  if (document.activeElement === campo) campo.setSelectionRange(pos, pos);
}

function lerPerfil() {
  return {
    valor: lerReais("finValor"), renda: lerReais("finRenda"), entrada: lerReais("finEntrada"),
    cotista: $("finCotista").value === "sim", temImovel: $("finImovel").value === "sim",
    prazo: Number($("finPrazo").value), sistema: $("finSistema").value, novas: $("finNovas").checked,
  };
}

function situacao(r) {
  if (r.impedimentos.length) return ["nao", "Não se aplica: " + r.impedimentos.join("; ")];
  const faltas = [];
  if (r.faltaEntrada) faltas.push(`faltam ${brl.format(r.faltaEntrada)} de entrada`);
  if (r.faltaRenda) faltas.push(`a renda teria de ser ${brl.format(r.rendaNecessaria)}`);
  return faltas.length ? ["quase", "Quase: " + faltas.join(" e ")] : ["sim", "Cabe no seu perfil"];
}

function cartaoLinha(r, p, melhor) {
  const linha = Fin.LINHAS.find((l) => l.id === r.id);
  const [classe, texto] = situacao(r);
  const sac = p.sistema === "sac";
  const dados = classe === "nao" ? "" : `
    <div class="fin-parcela"><strong>${brl.format(r.primeira)}</strong> <span>${sac ? `na 1ª parcela, caindo até ${brl.format(r.ultima)}` : "por mês, parcela fixa"}</span></div>
    <dl>
      <div><dt>Entrada${r.faltaEntrada ? " mínima" : ""}</dt><dd>${brl.format(r.entradaUsada)} (${pct(Math.round(r.entradaUsada / p.valor * 100))})</dd></div>
      <div><dt>Financiado</dt><dd>${brl.format(r.financiado)}</dd></div>
      ${r.subsidio ? `<div><dt>Subsídio estimado</dt><dd>${brl.format(r.subsidio)}</dd></div>` : ""}
      <div><dt>Juros no total</dt><dd>${brl.format(Math.max(0, r.total - r.financiado))}</dd></div>
      <div><dt>Renda para a parcela</dt><dd>${brl.format(r.rendaNecessaria)}</dd></div>
    </dl>${r.subsidio ? `<p class="nota">Se você compra sozinho e sem dependentes, o subsídio cai para ${brl.format(r.subsidioSozinho)}. Confirme o valor na Caixa.</p>` : ""}`;
  const compra = r.compraMaxima > 0
    ? `<button class="btn-sec" type="button" data-ver-ate="${r.compraMaxima}">Ver imóveis até ${esc(curtoExato(r.compraMaxima))}</button>
       <p class="nota">É o máximo por esta linha com a sua renda e entrada${r.limite === "entrada" ? ". Aumentar a entrada sobe esse valor" : ""}.</p>` : "";
  // A calculadora usa a taxa nominal: a efetiva do SBPE é convertida pela taxa do mês.
  const nominal = (Fin.taxaMensal(r.taxa, linha.tipoTaxa) * 1200).toFixed(2);
  const amortizar = classe === "nao" || !r.financiado ? ""
    : `<button class="simular" type="button" data-amortizar="${Math.round(r.financiado)}|${nominal}|${p.prazo}|${p.sistema}">E se eu pagar a mais?</button>`;
  return `<article class="fin-linha ${classe}">
    <header><h3>${esc(linha.nome)} <small>${esc(linha.sub)}</small></h3><b>${pct(r.taxa)} <small>ao ano</small></b></header>
    <p class="fin-situacao">${melhor ? "★ Menor taxa para você. " : ""}${esc(texto)}</p>${dados}${amortizar}${compra}
  </article>`;
}

function curtoExato(v) { return v >= 1e6 ? brl.format(v) : `R$ ${(v / 1000).toLocaleString("pt-BR")} mil`; }

function desenharFinanciamento() {
  const p = lerPerfil();
  guardar(K("financiamento"), { ...p, cotista: $("finCotista").value, temImovel: $("finImovel").value, prazo: $("finPrazo").value });
  desenharFaixas(p);
  if (!p.valor || !p.renda) {
    $("finResultado").innerHTML = `<p class="nota">Preencha o valor do imóvel e a renda da família para ver a comparação.</p>`;
    return;
  }
  const lista = Fin.comparar(p);
  $("finResultado").innerHTML = lista.map((r, n) => cartaoLinha(r, p, n === 0 && r.cabe)).join("");
}

const entradaTexto = (l) => {
  const sac = pct(Math.round((1 - l.cota.sac) * 100)), price = pct(Math.round((1 - l.cota.price) * 100));
  return sac === price ? sac : `${sac} no SAC, ${price} na Price`;
};
const rendaTexto = (l) => (l.rendaMax === Infinity ? "Qualquer renda" : l.rendaMin ? `${brl.format(l.rendaMin)} a ${brl.format(l.rendaMax)}` : `Até ${brl.format(l.rendaMax)}`);

function tabelaDaFaixa(l, p) {
  const taxas = (renda) => [true, false].map((cotista) => l.taxa({ ...p, renda, cotista }));
  const duasTaxas = l.degraus.some(([, ate]) => new Set(taxas(ate)).size > 1);
  const linhas = l.degraus.map(([de, ate]) => {
    const [com, sem] = taxas(ate), anual = p.cotista ? com : sem;
    const credito = Fin.maximoPelaRenda(ate, Fin.taxaMensal(anual, l.tipoTaxa), p.prazo, p.sistema);
    const limite = Math.min(credito, l.teto({ ...p, renda: ate }) * l.cota[p.sistema]);
    const aceita = (!l.soCotista || p.cotista) && !(l.semOutroImovel && p.temImovel);
    const minha = aceita && p.renda > de && p.renda <= ate;
    return `<tr${minha ? ' class="minha"' : ""}><th scope="row">${l.degraus.length === 1 || !de ? `Até ${brl.format(ate)}` : `${brl.format(de)} a ${brl.format(ate)}`}${minha ? " <em>você</em>" : ""}</th>
      ${duasTaxas ? `<td>${pct(com)}</td><td>${pct(sem)}</td>` : `<td>${pct(sem)}</td>`}<td>${esc(curtoExato(Math.floor(limite / 1000) * 1000))}</td></tr>`;
  }).join("");
  return `<table><thead><tr><th scope="col">Renda da família</th>${duasTaxas ? '<th scope="col">Com FGTS</th><th scope="col">Sem FGTS</th>' : '<th scope="col">Juros ao ano</th>'}<th scope="col">Financia até</th></tr></thead><tbody>${linhas}</tbody></table>`;
}

function subsidioTexto(l, p) {
  const exemplo = (renda) => Fin.subsidio({ ...p, renda, valor: Math.min(p.valor || Infinity, l.teto(p)) });
  if (!l.comSubsidio) return "Não tem";
  const [maior, menor] = [exemplo(Math.max(l.rendaMin + 1, 1750)), exemplo(Math.min(l.rendaMax, 4000))];
  return `De ${brl.format(menor)} a ${brl.format(maior)}, estimado${l.rendaMax > 4000 ? ", com renda até R$ 4 mil" : ""}`;
}

function blocoFaixa(l, p) {
  const teto = l.teto({ ...p, renda: Math.min(l.rendaMax, 13000) });
  const minha = p.renda > 0 && !p.temImovel && l.id === Fin.faixaDe(p.renda) && p.renda <= l.rendaMax;
  // Bloco de preço: teto da linha ou, sem teto no site, todos os imóveis.
  const cabem = dados.anuncios.filter((a) => ehMoradia(a) && a.preco <= teto).length;
  return `<article class="fin-faixa${minha ? " minha" : ""}" id="${esc(l.id)}">
    <header><h3>${esc(l.sub.startsWith("Faixa") || l.id === "classe-media" ? l.sub : l.nome)} <small>${esc(l.sub.startsWith("Faixa") || l.id === "classe-media" ? l.nome : l.sub)}</small></h3>${minha ? "<b>Sua faixa</b>" : ""}</header>
    <dl>
      <div><dt>Renda da família</dt><dd>${esc(rendaTexto(l))}</dd></div>
      <div><dt>Imóvel de até</dt><dd>${teto === Infinity ? "Sem teto para os imóveis do site" : esc(brl.format(teto))}</dd></div>
      <div><dt>Entrada mínima</dt><dd>${esc(entradaTexto(l))}</dd></div>
      <div><dt>Subsídio</dt><dd>${esc(subsidioTexto(l, p))}</dd></div>
      <div><dt>Quem já tem imóvel</dt><dd>${l.semOutroImovel ? "Não pode" : "Pode"}</dd></div>
      <div><dt>Prazo máximo</dt><dd>35 anos</dd></div>
    </dl>
    ${tabelaDaFaixa(l, p)}
    <ul>${l.pontos.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
    ${cabem ? `<button class="btn-sec" type="button" data-ver-ate="${teto === Infinity ? dados.busca.preco_max : teto}">Ver ${cabem === 1 ? "o imóvel" : `os ${cabem} imóveis`} nesse preço</button>` : ""}
  </article>`;
}

function desenharFaixas(p) {
  $("finFaixas").innerHTML = Fin.LINHAS.map((l) => blocoFaixa(l, p)).join("");
  $("finBase").textContent = `${p.prazo / 12} anos, ${p.sistema === "sac" ? "no SAC" : "na Price"}, ${p.cotista ? "com" : "sem"} FGTS`;
}

function desenharFontes() {
  $("finConferido").textContent = Fin.CONFERIDO_EM;
  $("finFontes").innerHTML = Fin.FONTES.map(([nome, url]) => `<li><a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(nome)}</a></li>`).join("");
}

const ABAS = ["imoveis", "terrenos", "sitios", "loteamentos", "planta", "leilao", "financiamento"];
const enderecoAmortizacao = () => location.hash === "#amortizacao";
const abriuNaAmortizacao = enderecoAmortizacao(); // lido por amortizacao.js, que carrega depois
const abaDoEndereco = () => (enderecoAmortizacao() ? "financiamento" : ABAS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "imoveis");

function trocarAba(aba, rolar = true) {
  document.body.dataset.aba = aba;
  for (const b of document.querySelectorAll(".aba")) b.setAttribute("aria-selected", String(b.dataset.ir === aba));
  const abas = document.querySelector(".abas"), ativa = abas.querySelector('[aria-selected="true"]');
  abas.scrollLeft = ativa.offsetLeft - (abas.clientWidth - ativa.offsetWidth) / 2;  // no celular as abas rolam de lado
  history.replaceState(null, "", aba === "imoveis" ? location.pathname + location.search : "#" + aba);
  if (aba === "financiamento") desenharFinanciamento();
  else if (LISTAS[aba] && aba !== abaLista) {  // de casas para terrenos: os filtros de uma não fazem sentido na outra
    abaLista = aba;
    if (dados.anuncios.length) limparFiltros();
  }
  if (rolar) window.scrollTo({ top: 0 });
}

function iniciarFinanciamento() {
  const s = { ...FIN_PADRAO, ...guardado(K("financiamento"), {}) };
  $("finValor").value = s.valor; $("finRenda").value = s.renda; $("finEntrada").value = s.entrada;
  FIN_CAMPOS_REAIS.forEach((id) => formatarReais($(id)));
  $("finCotista").value = s.cotista; $("finImovel").value = s.temImovel;
  $("finPrazo").value = String(s.prazo); $("finSistema").value = s.sistema; $("finNovas").checked = Boolean(s.novas);
  desenharFontes();
  trocarAba(abaDoEndereco(), false);
}

$("secFinanciamento").addEventListener("input", (e) => {
  e.stopPropagation(); // não redesenha a lista de imóveis a cada tecla
  if (FIN_CAMPOS_REAIS.includes(e.target.id)) formatarReais(e.target);
  desenharFinanciamento();
});
document.addEventListener("click", (e) => {
  const ir = e.target.closest("[data-ir]");
  if (ir) { trocarAba(ir.dataset.ir); return; }
  const simularImovel = e.target.closest("[data-simular]");
  if (simularImovel) {
    $("finValor").value = simularImovel.dataset.simular;
    formatarReais($("finValor"));
    trocarAba("financiamento");
    return;
  }
  const verAte = e.target.closest("[data-ver-ate]");
  if (verAte) {
    trocarAba("imoveis");
    limparFiltros();
    $("precoMax").value = verAte.dataset.verAte;
    desenhar();
  }
});
window.addEventListener("hashchange", () => {
  const amortizacao = enderecoAmortizacao();
  trocarAba(abaDoEndereco());
  if (amortizacao) irParaAmortizacao();
});
iniciarFinanciamento();
