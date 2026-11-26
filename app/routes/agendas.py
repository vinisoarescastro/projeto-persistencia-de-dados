from datetime import timedelta

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import case, select

from ..extensions import db
from ..models import Agenda, Situacao, Usuario, Vacina, contraindicacoes_do_usuario
from ..services import criar_agendamento, dar_baixa, doses_seguintes_pendentes
from ..utils import calcular_datas_doses, hoje, para_data, para_hora, para_inteiro

bp = Blueprint("agendas", __name__, url_prefix="/agendas")

# Ordem do Item 4: agendadas, depois realizadas, depois canceladas
ORDEM_SITUACAO = case({Situacao.AGENDADO: 1, Situacao.REALIZADO: 2, Situacao.CANCELADO: 3},
                      value=Agenda.situacao)


def _obter(id_):
    return db.session.get(Agenda, id_) or abort(404)


def _voltar():
    # Aceita só caminhos internos para evitar redirecionamento para outros sites
    url = request.form.get("voltar", "")
    return url if url.startswith("/") and not url.startswith("//") else None


def _filtros():
    a = request.args
    return {
        "situacao": a.get("situacao", ""),
        "data_ini": a.get("data_ini", ""),
        "data_fim": a.get("data_fim", ""),
        "usuario_id": para_inteiro(a.get("usuario_id")),
        "vacina_id": para_inteiro(a.get("vacina_id")),
        "atrasadas": a.get("atrasadas") == "1",
    }


@bp.route("/")
def listar():
    # Itens 2 e 3: listagem completa com filtros (situação, período, usuário, vacina)
    f = _filtros()
    consulta = select(Agenda).join(Agenda.usuario).join(Agenda.vacina)
    if f["situacao"] in Situacao.__members__:
        consulta = consulta.where(Agenda.situacao == Situacao[f["situacao"]])
    if para_data(f["data_ini"]):
        consulta = consulta.where(Agenda.data >= para_data(f["data_ini"]))
    if para_data(f["data_fim"]):
        consulta = consulta.where(Agenda.data <= para_data(f["data_fim"]))
    if f["usuario_id"]:
        consulta = consulta.where(Agenda.usuario_id == f["usuario_id"])
    if f["vacina_id"]:
        consulta = consulta.where(Agenda.vacina_id == f["vacina_id"])
    if f["atrasadas"]:
        consulta = consulta.where(Agenda.situacao == Situacao.AGENDADO, Agenda.data < hoje())
    # Canceladas/realizadas: mais recentes primeiro; demais: cronológico
    if f["situacao"] in ("CANCELADO", "REALIZADO"):
        consulta = consulta.order_by(Agenda.data_situacao.desc(), Agenda.data.desc())
    else:
        consulta = consulta.order_by(Agenda.data, Agenda.hora, Usuario.nome)
    agendas = db.session.scalars(consulta).all()
    return render_template("agendas/lista.html", agendas=agendas, f=f, **_opcoes())


@bp.route("/hoje")
def do_dia():
    # Item 4: agendas do dia (ou de uma data escolhida), ordenadas por situação e hora
    dia = para_data(request.args.get("data")) or hoje()
    agendas = db.session.scalars(
        select(Agenda).join(Agenda.usuario).where(Agenda.data == dia)
        .order_by(ORDEM_SITUACAO, Agenda.hora, Usuario.nome)).all()
    return render_template("agendas/hoje.html", agendas=agendas, dia=dia, um_dia=timedelta(days=1))


@bp.route("/<int:id_>")
def detalhe(id_):
    agenda = _obter(id_)
    mesmo_grupo = db.session.scalars(
        select(Agenda).where(Agenda.grupo == agenda.grupo).order_by(Agenda.dose)).all()
    conflitos = contraindicacoes_do_usuario(agenda.usuario, agenda.vacina)
    return render_template("agendas/detalhe.html", agenda=agenda, mesmo_grupo=mesmo_grupo,
                           conflitos=conflitos, seguintes=doses_seguintes_pendentes(agenda))


@bp.route("/nova", methods=["GET", "POST"])
def nova():
    # Regra importante: cria uma agenda para cada dose da vacina
    dados = {"usuario_id": para_inteiro(request.args.get("usuario_id")), "vacina_id": None,
             "data": hoje().isoformat(), "hora": "08:00", "observacoes": ""}
    erros, conflitos = [], []
    if request.method == "POST":
        fm = request.form
        dados = {"usuario_id": para_inteiro(fm.get("usuario_id")),
                 "vacina_id": para_inteiro(fm.get("vacina_id")),
                 "data": fm.get("data", ""), "hora": fm.get("hora", ""),
                 "observacoes": fm.get("observacoes", "").strip()}
        usuario = db.session.get(Usuario, dados["usuario_id"]) if dados["usuario_id"] else None
        vacina = db.session.get(Vacina, dados["vacina_id"]) if dados["vacina_id"] else None
        data, hora = para_data(dados["data"]), para_hora(dados["hora"])
        if not usuario:
            erros.append("Selecione o usuário.")
        if not vacina:
            erros.append("Selecione a vacina.")
        if not data:
            erros.append("Informe uma data válida.")
        if not hora:
            erros.append("Informe um horário válido.")
        if len(dados["observacoes"]) > 200:
            erros.append("As observações devem ter no máximo 200 caracteres.")

        # Item 7: bloqueia se houver contraindicação, a menos que o usuário confirme ciência
        confirmou = fm.get("confirmar_contraindicacao") == "1"
        if usuario and vacina:
            conflitos = contraindicacoes_do_usuario(usuario, vacina)
            if conflitos and not confirmou:
                erros.append("Atenção: o usuário possui alergia contraindicada para esta vacina. "
                             "Marque a confirmação para agendar mesmo assim.")

        if not erros:
            agendas = criar_agendamento(usuario, vacina, data, hora, dados["observacoes"],
                                        contraindicacao_confirmada=bool(conflitos))
            db.session.commit()
            datas = ", ".join(a.data.strftime("%d/%m/%Y") for a in agendas)
            flash(f"{len(agendas)} agenda(s) criada(s) para {usuario.nome} — "
                  f"{vacina.titulo}: {datas}.", "success")
            return redirect(url_for("usuarios.detalhe", id_=usuario.id))
    return render_template("agendas/form.html", dados=dados, erros=erros, conflitos=conflitos,
                           **_opcoes())


@bp.route("/previa")
def previa():
    # Usado pelo JavaScript do formulário: mostra as datas das doses e as contraindicações antes de salvar
    vacina = db.session.get(Vacina, para_inteiro(request.args.get("vacina_id"), 0))
    usuario = db.session.get(Usuario, para_inteiro(request.args.get("usuario_id"), 0))
    data = para_data(request.args.get("data"))
    if not vacina:
        return jsonify(datas=[], conflitos=[], esquema="")
    datas = calcular_datas_doses(data, vacina.doses, vacina.periodicidade, vacina.intervalo) if data else []
    conflitos = contraindicacoes_do_usuario(usuario, vacina) if usuario else []
    return jsonify(esquema=vacina.esquema_texto,
                   datas=[d.strftime("%d/%m/%Y") for d in datas],
                   conflitos=[a.nome for a in conflitos])


@bp.route("/<int:id_>/editar", methods=["GET", "POST"])
def editar(id_):
    # Só permite remarcar data/hora enquanto a agenda está "Agendado"
    agenda = _obter(id_)
    dados = {"data": agenda.data.isoformat(), "hora": agenda.hora.strftime("%H:%M"),
             "observacoes": agenda.observacoes or ""}
    erros = []
    if request.method == "POST":
        dados = {"data": request.form.get("data", ""), "hora": request.form.get("hora", ""),
                 "observacoes": request.form.get("observacoes", "").strip()}
        data, hora = para_data(dados["data"]), para_hora(dados["hora"])
        if agenda.situacao == Situacao.AGENDADO:
            if not data:
                erros.append("Informe uma data válida.")
            if not hora:
                erros.append("Informe um horário válido.")
        if len(dados["observacoes"]) > 200:
            erros.append("As observações devem ter no máximo 200 caracteres.")
        if not erros:
            if agenda.situacao == Situacao.AGENDADO:
                agenda.data, agenda.hora = data, hora
            agenda.observacoes = dados["observacoes"] or None
            db.session.commit()
            flash("Agenda atualizada.", "success")
            return redirect(url_for(".detalhe", id_=id_))
    return render_template("agendas/editar.html", agenda=agenda, dados=dados, erros=erros)


@bp.route("/<int:id_>/baixa", methods=["POST"])
def baixa(id_):
    # Item 5: marca como Realizado ou Cancelado com a data do dia
    agenda = _obter(id_)
    situacao = Situacao.__members__.get(request.form.get("situacao", ""))
    cancelar_seguintes = request.form.get("cancelar_seguintes") == "1"
    try:
        qtd = dar_baixa(agenda, situacao, cancelar_seguintes)
        db.session.commit()
        msg = f"Agenda marcada como {situacao.rotulo.lower()[:-1]}a em {hoje().strftime('%d/%m/%Y')}."
        if qtd > 1:
            msg += f" Também foram canceladas {qtd - 1} dose(s) seguinte(s)."
        flash(msg, "success")
    except ValueError as erro:
        db.session.rollback()
        flash(str(erro), "danger")
    return redirect(_voltar() or url_for(".detalhe", id_=id_))


@bp.route("/<int:id_>/excluir", methods=["POST"])
def excluir(id_):
    agenda = _obter(id_)
    usuario_id = agenda.usuario_id
    db.session.delete(agenda)
    db.session.commit()
    flash("Agenda excluída.", "success")
    voltar = _voltar()
    if voltar and f"/agendas/{id_}" not in voltar:
        return redirect(voltar)
    return redirect(url_for("usuarios.detalhe", id_=usuario_id))


def _opcoes():
    return {
        "usuarios": db.session.scalars(select(Usuario).order_by(Usuario.nome)).all(),
        "vacinas": db.session.scalars(select(Vacina).order_by(Vacina.titulo)).all(),
    }
