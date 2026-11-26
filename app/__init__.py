import os
import time

from flask import Flask
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from .extensions import db
from .models import Situacao
from .utils import PERIODICIDADES, SEXOS, UFS, descrever_intervalo, hoje

# Nome do aluno exibido no rodapé
PARTICIPANTES = os.environ.get("PARTICIPANTES", "Vinicius Soares Castro (matrícula 202206163)")


def create_app():
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL",
            "postgresql+psycopg://vacinacao:vacinacao@localhost:5432/vacinacao"),
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-chave-local"),
        SQLALCHEMY_ECHO=os.environ.get("SQL_ECHO") == "1",
    )
    db.init_app(app)

    from .routes.main import bp as main_bp
    from .routes.alergias import bp as alergias_bp
    from .routes.vacinas import bp as vacinas_bp
    from .routes.usuarios import bp as usuarios_bp
    from .routes.agendas import bp as agendas_bp
    for bp in (main_bp, alergias_bp, vacinas_bp, usuarios_bp, agendas_bp):
        app.register_blueprint(bp)

    @app.template_filter("data_br")
    def data_br(valor):
        return valor.strftime("%d/%m/%Y") if valor else "—"

    @app.template_filter("hora")
    def hora(valor):
        return valor.strftime("%H:%M") if valor else "—"

    @app.context_processor
    def globais():
        return {
            "Situacao": Situacao,
            "UFS": UFS,
            "SEXOS": SEXOS,
            "PERIODICIDADES": PERIODICIDADES,
            "descrever_intervalo": descrever_intervalo,
            "hoje": hoje(),
            "PARTICIPANTES": PARTICIPANTES,
        }

    @app.cli.command("seed")
    def seed_command():
        """Carrega dados de exemplo (somente se o banco estiver vazio)."""
        from .seed import carregar_exemplos
        print(carregar_exemplos())

    with app.app_context():
        _aguardar_banco()
        db.create_all()
        if os.environ.get("CARREGAR_EXEMPLOS") == "1":
            from .seed import carregar_exemplos
            carregar_exemplos()
        # Fecha as conexões antes do gunicorn criar os processos
        db.engine.dispose()

    return app


def _aguardar_banco(tentativas=30):
    """Espera o PostgreSQL aceitar conexões (útil ao subir pelo Docker)."""
    for i in range(tentativas):
        try:
            with db.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError:
            if i == tentativas - 1:
                raise
            time.sleep(1)
