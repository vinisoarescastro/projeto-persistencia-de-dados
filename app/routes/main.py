from flask import Blueprint, render_template
from sqlalchemy import func, select

from ..extensions import db
from ..models import Agenda, Alergia, Situacao, Usuario, Vacina
from ..utils import hoje

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    d = hoje()
    contar = lambda modelo: db.session.scalar(select(func.count(modelo.id)))
    totais = {
        "usuarios": contar(Usuario),
        "vacinas": contar(Vacina),
        "alergias": contar(Alergia),
        "agendas": contar(Agenda),
    }
    por_situacao_hoje = dict(db.session.execute(
        select(Agenda.situacao, func.count(Agenda.id))
        .where(Agenda.data == d).group_by(Agenda.situacao)
    ).all())
    atrasadas = db.session.scalar(
        select(func.count(Agenda.id)).where(Agenda.situacao == Situacao.AGENDADO, Agenda.data < d))
    proximas = db.session.scalars(
        select(Agenda).where(Agenda.situacao == Situacao.AGENDADO, Agenda.data > d)
        .order_by(Agenda.data, Agenda.hora).limit(5)
    ).all()
    return render_template("index.html", totais=totais, por_situacao_hoje=por_situacao_hoje,
                           atrasadas=atrasadas, proximas=proximas)
