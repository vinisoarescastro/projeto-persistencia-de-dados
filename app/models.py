# Mapeamento das tabelas do banco "vacinacao" (as adequações ao MER estão explicadas no readme.md)
import enum
from datetime import date, time
from decimal import Decimal

from sqlalchemy import (CHAR, Boolean, CheckConstraint, Column, Date, Enum, ForeignKey,
                        Integer, Numeric, String, Table, Time)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .extensions import db
from .utils import PERIODICIDADES, SEXOS, descrever_intervalo


class Situacao(enum.Enum):
    """Situação da agenda; a ordem aqui é a ordem de exibição do Item 4."""
    AGENDADO = "Agendado"
    REALIZADO = "Realizado"
    CANCELADO = "Cancelado"

    @property
    def rotulo(self):
        return self.value

    @property
    def cor(self):
        return {"AGENDADO": "primary", "REALIZADO": "success", "CANCELADO": "secondary"}[self.name]

    @property
    def icone(self):
        return {"AGENDADO": "calendar-event", "REALIZADO": "check-circle",
                "CANCELADO": "x-circle"}[self.name]


usuario_alergia = Table(
    "usuario_alergia",
    db.metadata,
    Column("usuario_id", ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True),
    Column("alergia_id", ForeignKey("alergias.id", ondelete="RESTRICT"), primary_key=True),
)

# Item 7: alergias que contraindicam cada vacina
vacina_alergia = Table(
    "vacina_alergia",
    db.metadata,
    Column("vacina_id", ForeignKey("vacinas.id", ondelete="CASCADE"), primary_key=True),
    Column("alergia_id", ForeignKey("alergias.id", ondelete="RESTRICT"), primary_key=True),
)


class Alergia(db.Model):
    __tablename__ = "alergias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)

    usuarios: Mapped[list["Usuario"]] = relationship(
        secondary=usuario_alergia, back_populates="alergias", order_by="Usuario.nome")
    vacinas_contraindicadas: Mapped[list["Vacina"]] = relationship(
        secondary=vacina_alergia, back_populates="contraindicacoes", order_by="Vacina.titulo")


class Vacina(db.Model):
    __tablename__ = "vacinas"
    __table_args__ = (
        CheckConstraint("doses >= 1", name="ck_vacinas_doses"),
        CheckConstraint("periodicidade IS NULL OR periodicidade BETWEEN 1 AND 4",
                        name="ck_vacinas_periodicidade"),
        CheckConstraint("intervalo IS NULL OR intervalo >= 1", name="ck_vacinas_intervalo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str] = mapped_column(String(60), nullable=False)
    descricao: Mapped[str | None] = mapped_column(String(200))
    doses: Mapped[int] = mapped_column(Integer, nullable=False)
    # Ficam nulos quando a vacina tem dose única
    periodicidade: Mapped[int | None] = mapped_column(Integer)
    intervalo: Mapped[int | None] = mapped_column(Integer)

    agendas: Mapped[list["Agenda"]] = relationship(back_populates="vacina")
    contraindicacoes: Mapped[list[Alergia]] = relationship(
        secondary=vacina_alergia, back_populates="vacinas_contraindicadas", order_by=Alergia.nome)

    @property
    def periodicidade_texto(self):
        if not self.periodicidade:
            return "—"
        return PERIODICIDADES[self.periodicidade][1].capitalize()

    @property
    def esquema_texto(self):
        if self.doses == 1:
            return "Dose única"
        return f"{self.doses} doses, {descrever_intervalo(self.periodicidade, self.intervalo)}"


class Usuario(db.Model):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("sexo IN ('M', 'F')", name="ck_usuarios_sexo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False)
    data_nascimento: Mapped[date] = mapped_column(Date, nullable=False)
    sexo: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    logradouro: Mapped[str | None] = mapped_column(String(60))
    numero: Mapped[Decimal | None] = mapped_column(Numeric(10, 0))
    setor: Mapped[str | None] = mapped_column(String(40))
    cidade: Mapped[str | None] = mapped_column(String(40))
    uf: Mapped[str | None] = mapped_column(CHAR(2))

    alergias: Mapped[list[Alergia]] = relationship(
        secondary=usuario_alergia, back_populates="usuarios", order_by=Alergia.nome)
    agendas: Mapped[list["Agenda"]] = relationship(back_populates="usuario")

    @property
    def sexo_texto(self):
        return SEXOS.get(self.sexo, self.sexo)

    @property
    def idade(self):
        from .utils import hoje
        h = hoje()
        n = self.data_nascimento
        return h.year - n.year - ((h.month, h.day) < (n.month, n.day))

    @property
    def endereco(self):
        partes = []
        if self.logradouro:
            partes.append(self.logradouro + (f", {int(self.numero)}" if self.numero is not None else ""))
        if self.setor:
            partes.append(self.setor)
        if self.cidade:
            partes.append(self.cidade + (f"/{self.uf}" if self.uf else ""))
        elif self.uf:
            partes.append(self.uf)
        return " - ".join(partes) or "—"


class Agenda(db.Model):
    __tablename__ = "agendas"
    __table_args__ = (
        CheckConstraint("dose >= 1", name="ck_agendas_dose"),
        # data_situacao só fica nula quando a agenda está "Agendado"
        CheckConstraint(
            "(situacao = 'AGENDADO' AND data_situacao IS NULL) OR "
            "(situacao <> 'AGENDADO' AND data_situacao IS NOT NULL)",
            name="ck_agendas_data_situacao"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    hora: Mapped[time] = mapped_column(Time, nullable=False)
    situacao: Mapped[Situacao] = mapped_column(
        Enum(Situacao, native_enum=False, length=10, validate_strings=True,
             create_constraint=True, name="ck_agendas_situacao"),
        nullable=False, default=Situacao.AGENDADO)
    data_situacao: Mapped[date | None] = mapped_column(Date)
    observacoes: Mapped[str | None] = mapped_column(String(200))

    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="RESTRICT"),
                                            nullable=False, index=True)
    vacina_id: Mapped[int] = mapped_column(ForeignKey("vacinas.id", ondelete="RESTRICT"),
                                           nullable=False, index=True)
    dose: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    grupo: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    contraindicacao_confirmada: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false")

    usuario: Mapped[Usuario] = relationship(back_populates="agendas")
    vacina: Mapped[Vacina] = relationship(back_populates="agendas")

    @property
    def dose_texto(self):
        return f"{self.dose}ª de {self.vacina.doses}" if self.vacina.doses > 1 else "Dose única"

    @property
    def atrasada(self):
        from .utils import hoje
        return self.situacao == Situacao.AGENDADO and self.data < hoje()


def contraindicacoes_do_usuario(usuario: Usuario, vacina: Vacina) -> list[Alergia]:
    """Item 7: retorna as alergias do usuário que contraindicam a vacina."""
    ids_usuario = {a.id for a in usuario.alergias}
    return [a for a in vacina.contraindicacoes if a.id in ids_usuario]
