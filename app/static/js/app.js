// Pede confirmação antes de enviar formulários de exclusão
document.addEventListener("submit", (e) => {
  const msg = e.target.dataset.confirmar;
  if (msg && !confirm(msg)) e.preventDefault();
});

// Linhas de tabela clicáveis levam à tela de detalhes
document.addEventListener("click", (e) => {
  const tr = e.target.closest("tr[data-href]");
  if (tr && !e.target.closest("a, button, form, input, label")) window.location = tr.dataset.href;
});

// Preenche o modal de "dar baixa" conforme o botão clicado
const modalBaixa = document.getElementById("modalBaixa");
if (modalBaixa) {
  modalBaixa.addEventListener("show.bs.modal", (e) => {
    const b = e.relatedTarget.dataset;
    const realizar = b.situacao === "REALIZADO";
    document.getElementById("formBaixa").action = `/agendas/${b.id}/baixa`;
    document.getElementById("modalBaixaSituacao").value = b.situacao;
    document.getElementById("modalBaixaVoltar").value = b.voltar || window.location.pathname + window.location.search;
    document.getElementById("modalBaixaTitulo").textContent = realizar ? "Confirmar aplicação" : "Cancelar agenda";
    document.getElementById("modalBaixaDescricao").textContent = b.descricao;
    const confirmar = document.getElementById("modalBaixaConfirmar");
    confirmar.className = "btn " + (realizar ? "btn-success" : "btn-danger");
    confirmar.textContent = realizar ? "Marcar como realizada" : "Cancelar agenda";
    const temSeguintes = !realizar && Number(b.seguintes) > 0;
    document.getElementById("blocoSeguintes").classList.toggle("d-none", !temSeguintes);
    document.getElementById("cancelarSeguintes").checked = false;
  });
}

// Filtro de texto para listas de checkboxes (alergias)
document.querySelectorAll("[data-filtrar]").forEach((input) => {
  const alvo = document.querySelector(input.dataset.filtrar);
  input.addEventListener("input", () => {
    const termo = input.value.toLowerCase();
    alvo.querySelectorAll(".form-check").forEach((item) => {
      item.classList.toggle("d-none", !item.textContent.toLowerCase().includes(termo));
    });
  });
});
