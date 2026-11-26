from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func, select

from ..extensions import db
from ..models import Agenda, Alergia, Vacina
from ..utils import PERIODICIDADES, para_inteiro

bp = Blueprint("vacinas", __name__, url_prefix="/vacinas")


def _obter(id_):
    return db.session.get(Vacina, id_) or abort(404)


@bp.route("/")
def listar():
    busca = request.args.get("q", "").strip()
    consulta = select(Vacina).order_by(Vacina.titulo)
    if busca:
        consulta = consulta.where(Vacina.titulo.ilike(f"%{busca}%"))
    vacinas = db.session.scalars(consulta).all()
    qtd_agendas = dict(db.session.execute(
        select(Agenda.vacina_id, func.count(Agenda.id)).group_by(Agenda.vacina_id)).all())
    return render_template("vacinas/lista.html", vacinas=vacinas, busca=busca,
                           qtd_agendas=qtd_agendas)


@bp.route("/<int:id_>")
def detalhe(id_):
    vacina = _obter(id_)
    por_situacao = dict(db.session.execute(
        select(Agenda.situacao, func.count(Agenda.id))
        .where(Agenda.vacina_id == id_).group_by(Agenda.situacao)).all())
    return render_template("vacinas/detalhe.html", vacina=vacina, por_situacao=por_situacao)


@bp.route("/nova", methods=["GET", "POST"])
@bp.route("/<int:id_>/editar", methods=["GET", "POST"])
def formulario(id_=None):
    vacina = _obter(id_) if id_ else None
    alergias = db.session.scalars(select(Alergia).order_by(Alergia.nome)).all()
    erros = []
    if vacina:
        dados = {"titulo": vacina.titulo, "descricao": vacina.descricao or "",
                 "doses": vacina.doses, "periodicidade": vacina.periodicidade,
                 "intervalo": vacina.intervalo,
                 "contraindicacoes": {a.id for a in vacina.contraindicacoes}}
    else:
        dados = {"titulo": "", "descricao": "", "doses": 1, "periodicidade": None,
                 "intervalo": None, "contraindicacoes": set()}

    if request.method == "POST":
        f = request.form
        dados = {
            "titulo": f.get("titulo", "").strip(),
            "descricao": f.get("descricao", "").strip(),
            "doses": para_inteiro(f.get("doses")),
            "periodicidade": para_inteiro(f.get("periodicidade")),
            "intervalo": para_inteiro(f.get("intervalo")),
            "contraindicacoes": {int(x) for x in f.getlist("contraindicacoes") if x.isdigit()},
        }
        if not dados["titulo"]:
            erros.append("Informe o título da vacina.")
        elif len(dados["titulo"]) > 60:
            erros.append("O título deve ter no máximo 60 caracteres.")
        if len(dados["descricao"]) > 200:
            erros.append("A descrição deve ter no máximo 200 caracteres.")
        doses = dados["doses"]
        if doses is None or doses < 1:
            erros.append("Doses é obrigatório e deve ser um inteiro maior ou igual a 1.")
        elif doses > 1:
            if dados["periodicidade"] not in PERIODICIDADES:
                erros.append("Para mais de uma dose, escolha a periodicidade.")
            if dados["intervalo"] is None or dados["intervalo"] < 1:
                erros.append("Para mais de uma dose, informe um intervalo inteiro maior ou igual a 1.")
        else:
            # Periodicidade/intervalo só fazem sentido com mais de uma dose.
            dados["periodicidade"] = dados["intervalo"] = None

        if vacina and vacina.agendas and (
                doses, dados["periodicidade"], dados["intervalo"]) != (
                vacina.doses, vacina.periodicidade, vacina.intervalo):
            erros.append("Não é possível alterar doses, periodicidade ou intervalo de uma vacina "
                         "que já possui agendas (as agendas existentes ficariam inconsistentes).")

        if not erros:
            if vacina is None:
                vacina = Vacina()
                db.session.add(vacina)
            vacina.titulo = dados["titulo"]
            vacina.descricao = dados["descricao"] or None
            vacina.doses = doses
            vacina.periodicidade = dados["periodicidade"]
            vacina.intervalo = dados["intervalo"]
            vacina.contraindicacoes = [a for a in alergias if a.id in dados["contraindicacoes"]]
            db.session.commit()
            flash(f"Vacina \"{vacina.titulo}\" salva com sucesso.", "success")
            return redirect(url_for(".detalhe", id_=vacina.id))
    return render_template("vacinas/form.html", vacina=vacina, dados=dados, alergias=alergias,
                           erros=erros)


@bp.route("/<int:id_>/excluir", methods=["POST"])
def excluir(id_):
    vacina = _obter(id_)
    if vacina.agendas:
        flash(f"Não é possível excluir \"{vacina.titulo}\": existem {len(vacina.agendas)} "
              "agenda(s) desta vacina. Exclua as agendas antes.", "danger")
        return redirect(url_for(".detalhe", id_=id_))
    db.session.delete(vacina)
    db.session.commit()
    flash(f"Vacina \"{vacina.titulo}\" excluída.", "success")
    return redirect(url_for(".listar"))


@bp.route("/<int:id_>/json")
def json(id_):
    v = _obter(id_)
    return jsonify(id=v.id, titulo=v.titulo, doses=v.doses, periodicidade=v.periodicidade,
                   intervalo=v.intervalo, esquema=v.esquema_texto,
                   contraindicacoes=[{"id": a.id, "nome": a.nome} for a in v.contraindicacoes])
