"""Constantes e funções auxiliares usadas em toda a aplicação."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

FUSO = ZoneInfo("America/Sao_Paulo")

# Periodicidade (conforme o MER): 1 - dia; 2 - semanas; 3 - meses; 4 - anos.
PERIODICIDADES = {
    1: ("dia", "dias"),
    2: ("semana", "semanas"),
    3: ("mês", "meses"),
    4: ("ano", "anos"),
}

UFS = [
    ("AC", "Acre"), ("AL", "Alagoas"), ("AP", "Amapá"), ("AM", "Amazonas"),
    ("BA", "Bahia"), ("CE", "Ceará"), ("DF", "Distrito Federal"),
    ("ES", "Espírito Santo"), ("GO", "Goiás"), ("MA", "Maranhão"),
    ("MT", "Mato Grosso"), ("MS", "Mato Grosso do Sul"), ("MG", "Minas Gerais"),
    ("PA", "Pará"), ("PB", "Paraíba"), ("PR", "Paraná"), ("PE", "Pernambuco"),
    ("PI", "Piauí"), ("RJ", "Rio de Janeiro"), ("RN", "Rio Grande do Norte"),
    ("RS", "Rio Grande do Sul"), ("RO", "Rondônia"), ("RR", "Roraima"),
    ("SC", "Santa Catarina"), ("SP", "São Paulo"), ("SE", "Sergipe"),
    ("TO", "Tocantins"),
]
SIGLAS_UF = {sigla for sigla, _ in UFS}

SEXOS = {"M": "Masculino", "F": "Feminino"}


def hoje() -> date:
    """Data do dia no fuso de Brasília (usada em data_situacao)."""
    return datetime.now(FUSO).date()


def descrever_intervalo(periodicidade, intervalo) -> str:
    if not periodicidade or not intervalo:
        return "—"
    singular, plural = PERIODICIDADES[periodicidade]
    return f"a cada {intervalo} {singular if intervalo == 1 else plural}"


def calcular_datas_doses(data_inicial: date, doses: int, periodicidade, intervalo) -> list[date]:
    """Calcula a data de cada dose a partir da data inicial (se o dia não existir no mês, usa o último dia)."""
    if doses <= 1 or not periodicidade or not intervalo:
        return [data_inicial]

    datas = []
    for i in range(doses):
        passo = i * intervalo
        if periodicidade == 1:
            datas.append(data_inicial + timedelta(days=passo))
        elif periodicidade == 2:
            datas.append(data_inicial + timedelta(weeks=passo))
        elif periodicidade == 3:
            datas.append(data_inicial + relativedelta(months=passo))
        elif periodicidade == 4:
            datas.append(data_inicial + relativedelta(years=passo))
        else:
            raise ValueError(f"Periodicidade inválida: {periodicidade}")
    return datas


def para_inteiro(valor, padrao=None):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        return padrao


def para_data(valor):
    try:
        return date.fromisoformat(str(valor).strip())
    except (TypeError, ValueError):
        return None


def para_hora(valor):
    try:
        return datetime.strptime(str(valor).strip()[:5], "%H:%M").time()
    except (TypeError, ValueError):
        return None
