from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy import func, select

from ..extensions import db
from ..models import Alergia

bp = Blueprint("alergias", __name__, url_prefix="/alergias")


def _obter(id_):
    return db.session.get(Alergia, id_) or abort(404)


@bp.route("/")
def listar():
    busca = request.args.get("q", "").strip()
    consulta = select(Alergia).order_by(Alergia.nome)
    if busca:
        consulta = consulta.where(Alergia.nome.ilike(f"%{busca}%"))
    return render_template("alergias/lista.html", alergias=db.session.scalars(consulta).all(),
                           busca=busca)


@bp.route("/<int:id_>")
def detalhe(id_):
    return render_template("alergias/detalhe.html", alergia=_obter(id_))


@bp.route("/nova", methods=["GET", "POST"])
@bp.route("/<int:id_>/editar", methods=["GET", "POST"])
def formulario(id_=None):
    alergia = _obter(id_) if id_ else None
    nome = alergia.nome if alergia else ""
    erros = []
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            erros.append("Informe o nome da alergia.")
        elif len(nome) > 40:
            erros.append("O nome deve ter no máximo 40 caracteres.")
        else:
            existente = db.session.scalar(
                select(Alergia).where(func.lower(Alergia.nome) == nome.lower()))
            if existente and existente is not alergia:
                erros.append(f"A alergia \"{nome}\" já está cadastrada.")
        if not erros:
            if alergia is None:
                alergia = Alergia()
                db.session.add(alergia)
            alergia.nome = nome
            db.session.commit()
            flash(f"Alergia \"{alergia.nome}\" salva com sucesso.", "success")
            return redirect(url_for(".listar"))
    return render_template("alergias/form.html", alergia=alergia, nome=nome, erros=erros)


@bp.route("/<int:id_>/excluir", methods=["POST"])
def excluir(id_):
    alergia = _obter(id_)
    vinculos = []
    if alergia.usuarios:
        vinculos.append(f"{len(alergia.usuarios)} usuário(s)")
    if alergia.vacinas_contraindicadas:
        vinculos.append(f"{len(alergia.vacinas_contraindicadas)} vacina(s) como contraindicação")
    if vinculos:
        flash(f"Não é possível excluir \"{alergia.nome}\": está vinculada a "
              f"{' e '.join(vinculos)}. Remova os vínculos antes.", "danger")
        return redirect(url_for(".detalhe", id_=id_))
    db.session.delete(alergia)
    db.session.commit()
    flash(f"Alergia \"{alergia.nome}\" excluída.", "success")
    return redirect(url_for(".listar"))
