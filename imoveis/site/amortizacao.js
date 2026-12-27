/* Calculadora de amortização, dentro da aba Financiamento. As contas ficam em amortizacao-regras.js.
 * Usa $, brl, esc, guardado, guardar e K do index.html, e lerReais, formatarReais e pct de financiamento.js. */
"use strict";
const AMO_PADRAO = { saldo: 256000, anual: "8,16", prazo: "360", sistema: "sac", extra: 500, cada: "1" };
const AMO_REAIS = ["amoSaldo", "amoExtra"];
const AMO_QUANDO = { 0: "uma vez, hoje", 1: "todo mês", 12: "uma vez por ano", 24: "a cada 2 anos" };
const PRAZO_MAX = 420, TAXA_MAX = 30;
const centavos = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

const numeroCom = (texto) => Number(String(texto).replace(",", ".").replace(/[^\d.]/g, "")) || 0;
function lerAmortizacao() {
  return {
    saldo: lerReais("amoSaldo"), anual: Math.min(numeroCom($("amoAnual").value), TAXA_MAX),
    prazo: Math.min(Math.round(numeroCom($("amoPrazo").value)), PRAZO_MAX),
    sistema: $("amoSistema").value, extra: lerReais("amoExtra"), cada: Number($("amoCada").value),
  };
}

function tempo(meses) {
  const anos = Math.floor(meses / 12), resto = meses % 12;
  const partes = [anos && `${anos} ${anos === 1 ? "ano" : "anos"}`, resto && `${resto} ${resto === 1 ? "mês" : "meses"}`].filter(Boolean);
  return partes.join(" e ") || "nada";
}

const faixaDeParcela = (r, p) => (!r.meses ? "Dívida quitada" : p.sistema === "price" && Math.abs(r.primeira - r.ultima) < 1
  ? `${brl.format(r.primeira)} por mês` : `${brl.format(r.primeira)} na 1ª, ${brl.format(r.ultima)} na última`);

function cartaoAmortizacao(titulo, nota, r, normal, p, melhor) {
  const economia = normal.juros - r.juros, menos = normal.meses - r.meses;
  return `<article class="fin-linha${melhor ? " sim" : ""}">
    <header><h3>${esc(titulo)} <small>${esc(nota)}</small></h3></header>
    <div class="fin-parcela"><strong>${brl.format(economia)}</strong> <span>de juros a menos</span></div>
    <dl>
      <div><dt>Termina em</dt><dd>${r.meses ? esc(tempo(r.meses)) : "Hoje"}${menos ? `, ${esc(tempo(menos))} antes` : ""}</dd></div>
      <div><dt>Juros no total</dt><dd>${brl.format(r.juros)}</dd></div>
      <div><dt>Parcela</dt><dd>${esc(faixaDeParcela(r, p))}</dd></div>
      <div><dt>Você põe a mais</dt><dd>${brl.format(r.extras)}</dd></div>
    </dl>
  </article>`;
}

function explicacao(p, normal) {
  const [mes] = normal.linhas, mensal = p.anual / 12;
  const taxa = mensal.toLocaleString("pt-BR", { maximumFractionDigits: 4 }) + "%";
  const passo2 = p.sistema === "sac"
    ? `<li><b>Parte da dívida:</b> dívida dividida pelos meses. ${brl.format(p.saldo)} ÷ ${p.prazo} = <b>${centavos.format(mes.amortizacao)}</b>. No SAC esse valor é igual todo mês.</li>
       <li><b>Parcela:</b> juros mais a parte da dívida. ${centavos.format(mes.juros)} + ${centavos.format(mes.amortizacao)} = <b>${centavos.format(mes.parcela)}</b>.</li>`
    : `<li><b>Parcela:</b> na Price ela é fixa e sai da fórmula dívida × taxa ÷ (1 − (1 + taxa)<sup>−meses</sup>) = <b>${centavos.format(mes.parcela)}</b>.</li>
       <li><b>Parte da dívida:</b> o que sobra da parcela depois dos juros. ${centavos.format(mes.parcela)} − ${centavos.format(mes.juros)} = <b>${centavos.format(mes.amortizacao)}</b>.</li>`;
  return `<ol>
    <li><b>Juros do mês:</b> dívida vezes a taxa mensal. A taxa mensal é ${pct(p.anual)} ÷ 12 = ${taxa}. ${brl.format(p.saldo)} × ${taxa} = <b>${centavos.format(mes.juros)}</b>.</li>
    ${passo2}
    <li><b>Mês seguinte:</b> a dívida cai para ${centavos.format(mes.saldo)}, e a conta se repete sobre esse valor.</li>
  </ol>
  <p>O dinheiro a mais vai inteiro para a dívida. Como os juros são cobrados sobre ela, cada real pago antes deixa de render juros para o banco em todos os meses que faltam.</p>`;
}

function tabelaPorAno(r) {
  const linhas = Amortizacao.porAno(r.linhas).map((a) => `<tr><th scope="row">${a.ano}º</th><td>${brl.format(a.parcelas)}</td><td>${brl.format(a.juros)}</td><td>${brl.format(a.extra)}</td><td>${brl.format(Math.max(0, a.saldo))}</td></tr>`).join("");
  return `<table><thead><tr><th scope="col">Ano</th><th scope="col">Parcelas</th><th scope="col">Juros</th><th scope="col">A mais</th><th scope="col">Falta pagar</th></tr></thead><tbody>${linhas}</tbody></table>`;
}

function desenharAmortizacao() {
  const p = lerAmortizacao();
  guardar(K("amortizacao"), { ...p, anual: $("amoAnual").value, prazo: $("amoPrazo").value, cada: $("amoCada").value });
  const normal = Amortizacao.simular({ ...p, extra: 0, modo: "prazo" });
  $("amoDetalhes").hidden = !normal;
  if (!normal) {
    $("amoResultado").innerHTML = `<p class="nota">Preencha quanto falta pagar e quantos meses faltam.</p>`;
    return;
  }
  const semExtra = `<p class="amo-base">Sem pagar a mais: ${esc(tempo(normal.meses))}, ${brl.format(normal.juros)} de juros. Parcela: ${esc(faixaDeParcela(normal, p))}.</p>`;
  const prazo = Amortizacao.simular({ ...p, modo: "prazo" }), parcela = Amortizacao.simular({ ...p, modo: "parcela" });
  $("amoResultado").innerHTML = semExtra + (p.extra
    ? cartaoAmortizacao("Reduzir o prazo", "Acaba antes. É a que mais economiza.", prazo, normal, p, prazo.juros < parcela.juros)
      + cartaoAmortizacao("Reduzir a parcela", p.cada ? "A parcela cai a cada pagamento extra." : "Alivia o mês e mantém o prazo.", parcela, normal, p, false)
    : `<p class="nota">Preencha quanto você pagaria a mais para ver a economia.</p>`);
  $("amoExplica").innerHTML = explicacao(p, normal);
  $("amoTabelaTitulo").textContent = p.extra ? `Ano a ano, reduzindo o prazo com ${brl.format(p.extra)} a mais ${AMO_QUANDO[p.cada]}` : "Ano a ano, sem pagar a mais";
  $("amoTabela").innerHTML = prazo.meses ? tabelaPorAno(prazo) : `<p class="nota">Esse valor quita a dívida hoje.</p>`;
}

function preencherAmortizacao(s) {
  $("amoSaldo").value = Math.round(s.saldo); $("amoExtra").value = s.extra;
  AMO_REAIS.forEach((id) => formatarReais($(id)));
  $("amoAnual").value = s.anual; $("amoPrazo").value = s.prazo; $("amoSistema").value = s.sistema; $("amoCada").value = String(s.cada);
  desenharAmortizacao();
}
const irParaAmortizacao = () => $("amortizacao").scrollIntoView();

$("amortizacao").addEventListener("input", (e) => {
  e.stopPropagation(); // não refaz a comparação das linhas da Caixa
  if (AMO_REAIS.includes(e.target.id)) formatarReais(e.target);
  desenharAmortizacao();
});
document.addEventListener("click", (e) => {
  if (e.target.closest("[data-ir-amortizacao]")) { irParaAmortizacao(); return; }
  const botao = e.target.closest("[data-amortizar]");
  if (!botao) return;
  const [saldo, anual, prazo, sistema] = botao.dataset.amortizar.split("|");
  preencherAmortizacao({ ...lerAmortizacao(), saldo: Number(saldo), anual: anual.replace(".", ","), prazo, sistema });
  irParaAmortizacao();
});
preencherAmortizacao({ ...AMO_PADRAO, ...guardado(K("amortizacao"), {}) });
// Espera as fontes: elas mudam a altura do que está acima e a página pararia no lugar errado.
if (abriuNaAmortizacao) document.fonts.ready.then(() => requestAnimationFrame(irParaAmortizacao));
