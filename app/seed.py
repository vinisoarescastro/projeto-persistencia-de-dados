"""Dados de exemplo para a demonstração (só carrega se o banco estiver vazio)."""
from datetime import date, time, timedelta

from dateutil.relativedelta import relativedelta
from sqlalchemy import func, select

from .extensions import db
from .models import Agenda, Alergia, Situacao, Usuario, Vacina
from .services import criar_agendamento
from .utils import hoje


def carregar_exemplos():
    if db.session.scalar(select(func.count(Vacina.id))):
        return "Banco já possui dados; exemplos não carregados."

    nomes_alergias = ["Ovo", "Gelatina", "Levedura", "Látex", "Neomicina",
                      "Polietilenoglicol (PEG)", "Penicilina", "Dipirona", "Frutos do mar"]
    al = {nome: Alergia(nome=nome) for nome in nomes_alergias}
    db.session.add_all(al.values())

    def vacina(titulo, descricao, doses, periodicidade=None, intervalo=None, contra=()):
        v = Vacina(titulo=titulo, descricao=descricao, doses=doses,
                   periodicidade=periodicidade, intervalo=intervalo,
                   contraindicacoes=[al[c] for c in contra])
        db.session.add(v)
        return v

    hep_b = vacina("Hepatite B", "Previne a infecção pelo vírus da hepatite B.", 3, 3, 2, ["Levedura"])
    gripe = vacina("Influenza (Gripe)", "Vacina anual contra os vírus influenza.", 1, contra=["Ovo"])
    triplice = vacina("Tríplice viral (SCR)", "Sarampo, caxumba e rubéola.", 2, 3, 3,
                      ["Gelatina", "Neomicina"])
    covid = vacina("COVID-19", "Esquema primário contra a COVID-19.", 2, 2, 8,
                   ["Polietilenoglicol (PEG)"])
    hpv = vacina("HPV", "Papilomavírus humano.", 2, 3, 6, ["Levedura"])
    febre = vacina("Febre amarela", "Dose única para residentes e viajantes de áreas de risco.",
                   1, contra=["Ovo"])
    raiva = vacina("Raiva (pré-exposição)", "Indicada para profissionais expostos ao vírus.", 3, 1, 7)
    tetano = vacina("Antitetânica (reforços)",
                    "Exemplo do enunciado: 5 doses, periodicidade anual, intervalo de 3.", 5, 4, 3)

    def usuario(nome, nasc, sexo, logradouro, numero, setor, cidade, uf, alergias=()):
        u = Usuario(nome=nome, data_nascimento=nasc, sexo=sexo, logradouro=logradouro,
                    numero=numero, setor=setor, cidade=cidade, uf=uf,
                    alergias=[al[a] for a in alergias])
        db.session.add(u)
        return u

    ana = usuario("Ana Beatriz Souza", date(1995, 3, 14), "F", "Rua 10", 120, "Setor Oeste",
                  "Goiânia", "GO", ["Ovo"])
    bruno = usuario("Bruno Henrique Lima", date(1988, 11, 2), "M", "Avenida T-63", 1500,
                    "Setor Bueno", "Goiânia", "GO")
    carla = usuario("Carla Mendes Rocha", date(2001, 7, 21), "F", "Rua 5", 45, "Centro",
                    "Anápolis", "GO", ["Levedura", "Penicilina"])
    diego = usuario("Diego Fernandes", date(1979, 1, 30), "M", "Quadra 302", 8, "Asa Sul",
                    "Brasília", "DF", ["Dipirona"])
    elisa = usuario("Elisa Carvalho", date(2010, 5, 9), "F", "Rua das Flores", 77, "Jardim América",
                    "Goiânia", "GO")
    fabio = usuario("Fábio Nogueira", date(1965, 9, 17), "M", "Rua 1", 300, "Setor Sul",
                    "Aparecida de Goiânia", "GO", ["Frutos do mar", "Látex"])

    d = hoje()

    def baixa(agenda, situacao, quando=None):
        agenda.situacao = situacao
        agenda.data_situacao = quando or agenda.data

    # Hepatite B iniciada há 2 meses: 1ª realizada, 2ª hoje, 3ª futura.
    a = criar_agendamento(bruno, hep_b, d - relativedelta(months=2), time(8, 30))
    baixa(a[0], Situacao.REALIZADO)

    # Tríplice viral: 1ª realizada há 3 meses, 2ª hoje já realizada.
    a = criar_agendamento(elisa, triplice, d - relativedelta(months=3), time(9, 0))
    baixa(a[0], Situacao.REALIZADO)
    baixa(a[1], Situacao.REALIZADO, d)

    # Gripe hoje cancelada.
    a = criar_agendamento(diego, gripe, d, time(10, 15), "Paciente pediu para remarcar.")
    baixa(a[0], Situacao.CANCELADO, d)

    # Gripe hoje agendada (outro horário).
    criar_agendamento(fabio, gripe, d, time(14, 0))

    # COVID-19 hoje (1ª dose) e 2ª em 8 semanas.
    criar_agendamento(carla, covid, d, time(11, 0))

    # HPV para Elisa: futuro.
    criar_agendamento(elisa, hpv, d + timedelta(days=5), time(15, 30))

    # Raiva para Bruno: iniciada há 10 dias; 1ª realizada, 2ª atrasada (não compareceu), 3ª futura.
    a = criar_agendamento(bruno, raiva, d - timedelta(days=10), time(7, 45))
    baixa(a[0], Situacao.REALIZADO)

    # Febre amarela para Ana (alérgica a ovo): agendada ciente da contraindicação, depois cancelada.
    a = criar_agendamento(ana, febre, d - timedelta(days=20), time(13, 0),
                          "Cancelada após avaliação médica (alergia a ovo).",
                          contraindicacao_confirmada=True)
    baixa(a[0], Situacao.CANCELADO, d - timedelta(days=21))

    # Antitetânica (exemplo do enunciado, 5 doses a cada 3 anos).
    a = criar_agendamento(diego, tetano, d - relativedelta(years=3), time(16, 0))
    baixa(a[0], Situacao.REALIZADO)

    # Hepatite B para Fábio: cancelada com as doses seguintes.
    a = criar_agendamento(fabio, hep_b, d - timedelta(days=15), time(9, 30))
    for ag in a:
        baixa(ag, Situacao.CANCELADO, d - timedelta(days=15))

    db.session.commit()
    total = db.session.scalar(select(func.count(Agenda.id)))
    return f"Exemplos carregados: {len(nomes_alergias)} alergias, 8 vacinas, 6 usuários, {total} agendas."
