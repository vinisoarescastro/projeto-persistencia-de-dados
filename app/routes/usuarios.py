from collections import OrderedDict

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy import select

from ..extensions import db
from ..models import Agenda, Alergia, Situacao, Usuario
from ..utils import SEXOS, SIGLAS_UF, hoje, para_data, para_inteiro

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")

LIMITES = {"nome": 60, "logradouro": 60, "setor": 40, "cidade": 40}


def _obter(id_):
    return db.session.get(Usuario, id_) or abort(404)


@bp.route("/")
def listar():
    busca = request.args.get("q", "").strip()
    consulta = select(Usuario).order_by(Usuario.nome)
    if busca:
        consulta = consulta.where(Usuario.nome.ilike(f"%{busca}%"))
    return render_template("usuarios/lista.html", usuarios=db.session.scalars(consulta).all(),
                           busca=busca)


@bp.route("/<int:id_>")
def detalhe(id_):
    # Item 6: agendamentos do usuário agrupados por vacinação (cada grupo = uma vacina com suas doses)
    usuario = _obter(id_)
    agendas = db.session.scalars(
        select(Agenda).where(Agenda.usuario_id == id_).order_by(Agenda.data, Agenda.hora)).all()
    grupos = OrderedDict()
    for ag in agendas:
        grupos.setdefault(ag.grupo, []).append(ag)
    vacinacoes = []
    for doses in grupos.values():
        realizadas = sum(1 for a in doses if a.situacao == Situacao.REALIZADO)
        vacinacoes.append({"vacina": doses[0].vacina, "doses": doses, "realizadas": realizadas,
                           "total": doses[0].vacina.doses})
    resumo = {s: sum(1 for a in agendas if a.situacao == s) for s in Situacao}
    return render_template("usuarios/detalhe.html", usuario=usuario, agendas=agendas,
                           vacinacoes=vacinacoes, resumo=resumo)


@bp.route("/novo", methods=["GET", "POST"])
@bp.route("/<int:id_>/editar", methods=["GET", "POST"])
def formulario(id_=None):
    usuario = _obter(id_) if id_ else None
    alergias = db.session.scalars(select(Alergia).order_by(Alergia.nome)).all()
    erros = []
    if usuario:
        dados = {c: getattr(usuario, c) or "" for c in
                 ("nome", "sexo", "logradouro", "setor", "cidade", "uf")}
        dados["data_nascimento"] = usuario.data_nascimento.isoformat()
        dados["numero"] = int(usuario.numero) if usuario.numero is not None else ""
        dados["alergias"] = {a.id for a in usuario.alergias}
    else:
        dados = {"nome": "", "sexo": "", "logradouro": "", "setor": "", "cidade": "", "uf": "GO",
                 "data_nascimento": "", "numero": "", "alergias": set()}

    if request.method == "POST":
        f = request.form
        dados = {c: f.get(c, "").strip() for c in
                 ("nome", "sexo", "logradouro", "setor", "cidade", "uf", "data_nascimento", "numero")}
        dados["alergias"] = {int(x) for x in f.getlist("alergias") if x.isdigit()}

        if not dados["nome"]:
            erros.append("Informe o nome.")
        nascimento = para_data(dados["data_nascimento"])
        if not nascimento:
            erros.append("Informe uma data de nascimento válida.")
        elif nascimento > hoje():
            erros.append("A data de nascimento não pode ser futura.")
        if dados["sexo"] not in SEXOS:
            erros.append("Selecione o sexo (Masculino ou Feminino).")
        if dados["uf"] and dados["uf"] not in SIGLAS_UF:
            erros.append("Selecione uma UF válida.")
        for campo, limite in LIMITES.items():
            if len(dados[campo]) > limite:
                erros.append(f"O campo {campo} deve ter no máximo {limite} caracteres.")
        numero = para_inteiro(dados["numero"])
        if dados["numero"] and (numero is None or numero < 0):
            erros.append("O número do endereço deve ser um valor numérico.")

        if not erros:
            if usuario is None:
                usuario = Usuario()
                db.session.add(usuario)
            usuario.nome = dados["nome"]
            usuario.data_nascimento = nascimento
            usuario.sexo = dados["sexo"]
            usuario.logradouro = dados["logradouro"] or None
            usuario.numero = numero
            usuario.setor = dados["setor"] or None
            usuario.cidade = dados["cidade"] or None
            usuario.uf = dados["uf"] or None
            usuario.alergias = [a for a in alergias if a.id in dados["alergias"]]
            db.session.commit()
            flash(f"Usuário \"{usuario.nome}\" salvo com sucesso.", "success")
            return redirect(url_for(".detalhe", id_=usuario.id))
    return render_template("usuarios/form.html", usuario=usuario, dados=dados, alergias=alergias,
                           erros=erros)


@bp.route("/<int:id_>/excluir", methods=["POST"])
def excluir(id_):
    usuario = _obter(id_)
    if usuario.agendas:
        flash(f"Não é possível excluir \"{usuario.nome}\": existem {len(usuario.agendas)} "
              "agenda(s) deste usuário. Exclua as agendas antes.", "danger")
        return redirect(url_for(".detalhe", id_=id_))
    db.session.delete(usuario)
    db.session.commit()
    flash(f"Usuário \"{usuario.nome}\" excluído.", "success")
    return redirect(url_for(".listar"))
