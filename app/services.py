"""Regras de negócio das agendas."""
import uuid

from sqlalchemy import select

from .extensions import db
from .models import Agenda, Situacao, Usuario, Vacina
from .utils import calcular_datas_doses, hoje


def criar_agendamento(usuario: Usuario, vacina: Vacina, data_inicial, hora,
                      observacoes=None, contraindicacao_confirmada=False) -> list[Agenda]:
    """Cria uma agenda para cada dose da vacina, conforme doses, periodicidade e intervalo."""
    grupo = str(uuid.uuid4())
    datas = calcular_datas_doses(data_inicial, vacina.doses, vacina.periodicidade, vacina.intervalo)
    agendas = [
        Agenda(
            usuario=usuario,
            vacina=vacina,
            data=data,
            hora=hora,
            dose=numero,
            grupo=grupo,
            situacao=Situacao.AGENDADO,
            observacoes=observacoes or None,
            contraindicacao_confirmada=contraindicacao_confirmada,
        )
        for numero, data in enumerate(datas, start=1)
    ]
    db.session.add_all(agendas)
    return agendas


def dar_baixa(agenda: Agenda, nova_situacao: Situacao, cancelar_seguintes=False) -> int:
    """Item 5: dá baixa com a data do dia e, se pedido, cancela as doses seguintes; retorna quantas mudaram."""
    if agenda.situacao != Situacao.AGENDADO:
        raise ValueError("Somente agendas com situação \"Agendado\" podem receber baixa.")
    if nova_situacao not in (Situacao.REALIZADO, Situacao.CANCELADO):
        raise ValueError("Situação de baixa inválida.")

    data_do_dia = hoje()
    agenda.situacao = nova_situacao
    agenda.data_situacao = data_do_dia
    alteradas = 1

    if nova_situacao == Situacao.CANCELADO and cancelar_seguintes:
        seguintes = db.session.scalars(
            select(Agenda).where(
                Agenda.grupo == agenda.grupo,
                Agenda.dose > agenda.dose,
                Agenda.situacao == Situacao.AGENDADO,
            )
        ).all()
        for outra in seguintes:
            outra.situacao = Situacao.CANCELADO
            outra.data_situacao = data_do_dia
            alteradas += 1
    return alteradas


def doses_seguintes_pendentes(agenda: Agenda) -> int:
    return db.session.scalar(
        select(db.func.count(Agenda.id)).where(
            Agenda.grupo == agenda.grupo,
            Agenda.dose > agenda.dose,
            Agenda.situacao == Situacao.AGENDADO,
        )
    ) or 0
