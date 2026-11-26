# Agendamento de Vacinas

Trabalho da disciplina de Persistência de Dados.

**Aluno:** Vinicius Soares Castro (matrícula 202206163)

## 1. Tecnologias

O projeto foi feito em Python, por isso este arquivo traz o manual de instalação e execução, e a pasta `docs` traz o PDF sobre o framework de persistência.

| Tecnologia | Uso no projeto |
|---|---|
| Python 3.12 + Flask | Aplicação web (no lugar de Servlets) |
| Jinja2 | Páginas HTML (no lugar de JSP) |
| SQLAlchemy 2.0 | Framework de persistência (no lugar de Hibernate/JPA) |
| PostgreSQL 16 | Banco de dados `vacinacao` |
| HTML, Bootstrap 5 e JavaScript | Telas |
| pip (`requirements.txt`) | Gerência de pacotes (no lugar do Maven) |
| Docker | Executa o banco e a aplicação |

## 2. Como executar

### Pré-requisito

Instalar o Docker Desktop (https://www.docker.com/products/docker-desktop/) e deixá-lo aberto. Não é preciso instalar Python nem PostgreSQL.

### Passo a passo

1. Abra um terminal na pasta do projeto.
2. Rode o comando:
   ```
   docker compose up -d --build
   ```
3. Acesse no navegador: http://localhost:5000

Ao iniciar, o sistema cria as tabelas sozinho e carrega dados de exemplo se o banco estiver vazio.

### Outros comandos

| Ação | Comando |
|---|---|
| Parar o sistema | `docker compose down` |
| Parar e apagar o banco | `docker compose down -v` |
| Ver os logs | `docker compose logs -f web` |
| Acessar o banco pelo terminal | `docker exec -it vacinacao-db psql -U vacinacao -d vacinacao` |

Dados do banco: nome `vacinacao`, usuário `vacinacao`, senha `vacinacao`, porta `5432`.

## 3. Funcionalidades

| Item | Onde encontrar |
|---|---|
| 1. CRUD | Menus Vacinas, Alergias, Usuários e Agendas (incluir, consultar, alterar e excluir) |
| 2. Listagens | Uma tela de listagem para cada tabela, com busca |
| 3. Canceladas e Realizadas | Tela Agendas, botões "Cancelados" e "Realizados" |
| 4. Agendas do dia | Menu "Agenda do dia": agendadas, depois realizadas e depois canceladas |
| 5. Dar baixa | Botões "Realizada" e "Cancelar"; a data da situação é a data do dia |
| 6. Agendamentos do usuário | Tela do usuário, aba "Cartão de vacinação" |
| 7. Nova funcionalidade | Contraindicação por alergia (explicada no PDF da pasta `docs`) |

### Regras de negócio

- Ao agendar, o sistema cria uma agenda para cada dose da vacina, de acordo com a periodicidade e o intervalo. A data de cada dose é calculada a partir da primeira. Se o dia não existir no mês (por exemplo, 29/02 em ano não bissexto), é usado o último dia do mês.
- A situação da agenda é um ENUM (`Situacao` em `app/models.py`) com os valores Agendado, Realizado e Cancelado.
- A data da situação fica vazia enquanto a agenda está como Agendado.
- Só é possível dar baixa em agendas com situação Agendado. Ao cancelar, o sistema pergunta se as doses seguintes também devem ser canceladas.
- Periodicidade e intervalo só são pedidos quando a vacina tem mais de uma dose.
- Não é possível excluir registros que têm vínculos (por exemplo, uma vacina que já tem agendas). O sistema mostra uma mensagem explicando o motivo.

## 4. Mudanças no modelo de dados

A estrutura completa está em `sql/schema.sql`.

| Mudança | Motivo |
|---|---|
| Colunas `usuario_id` e `vacina_id` em agendas | Chaves estrangeiras dos relacionamentos mostrados no diagrama |
| Coluna `dose` em agendas | O Item 6 pede o número da dose |
| Coluna `grupo` em agendas | Liga as doses de um mesmo agendamento (usado para cancelar as doses seguintes) |
| Tabela `usuario_alergia` | O relacionamento entre usuários e alergias é N:N |
| Periodicidade e intervalo aceitam nulo | Só fazem sentido quando a vacina tem mais de uma dose |
| Tabela `vacina_alergia` e coluna `contraindicacao_confirmada` | Nova funcionalidade do Item 7 |

## 5. Estrutura de pastas

| Pasta ou arquivo | Conteúdo |
|---|---|
| `app/models.py` | Classes mapeadas para as tabelas |
| `app/routes/` | Rotas de cada cadastro |
| `app/services.py` | Regras de agendamento e baixa |
| `app/utils.py` | Cálculo das datas das doses e funções auxiliares |
| `app/seed.py` | Dados de exemplo |
| `app/templates/` | Páginas HTML |
| `app/static/` | CSS e JavaScript |
| `sql/schema.sql` | Estrutura do banco |
| `docs/` | PDFs do Item 7 e do SQLAlchemy |
| `video.txt` | Link do vídeo |
