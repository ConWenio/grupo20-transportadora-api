# grupo20-transportadora-api

API REST para cadastro e acompanhamento de entregas de uma transportadora. Ela permite cadastrar, consultar, editar e excluir entregas, filtrar a listagem, avançar o status de cada entrega seguindo um fluxo definido e obter um resumo geral com totais e atrasos. Também tem cadastros de clientes, motoristas, rotas e veículos, ligados às entregas por chave estrangeira.

## Tecnologias

- Python 3
- Django 5.2
- Django REST Framework 3.18
- MySQL 8.0 em Docker Compose
- Charset `utf8mb4`

As versões exatas estão em [`requirements.txt`](requirements.txt).

## Pré-requisitos

- **Git**
- **Python 3.10 ou mais novo** (o Django 5.2 exige no mínimo 3.10)
- **Docker com Docker Compose** (no Windows, o Docker Desktop já traz os dois)
- **Bibliotecas de sistema para o `mysqlclient`**: o `mysqlclient` é o driver que o Django usa para falar com o MySQL. No Linux ele é compilado na hora do `pip install` e precisa dos pacotes abaixo.

Ubuntu/Debian:

```bash
sudo apt install python3-dev python3-venv default-libmysqlclient-dev build-essential pkg-config
```

Fedora:

```bash
sudo dnf install python3-devel mariadb-connector-c-devel gcc pkgconf-pkg-config
```

Windows: o `mysqlclient` 2.3.2 já tem pacote pronto (wheel) para Python 64 bits 3.12, 3.13 e 3.14, então não precisa instalar nada além do Python. Use uma dessas versões.

## Como instalar e rodar

### 1. Clonar o repositório

```bash
git clone https://github.com/ConWenio/grupo20-transportadora-api.git
cd grupo20-transportadora-api
```

### 2. Criar o arquivo `.env`

O `.env` guarda as configurações do banco. Ele é lido pelo Docker Compose (para criar o banco) e pelo Django (em `config/settings.py`, com `python-dotenv`). Ele está no `.gitignore` e **não deve ser enviado ao Git**.

```bash
# Linux/macOS
cp .env.example .env
```

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

Depois abra o `.env` e troque os valores de exemplo:

| Variável | Valor no `.env.example` | Para que serve |
| --- | --- | --- |
| `DB_NAME` | `db_name` | Nome do banco. O container cria esse banco na primeira vez que sobe (`MYSQL_DATABASE`) e o Django usa ele. |
| `DB_USER` | `db_user` | Usuário da aplicação. O container cria esse usuário (`MYSQL_USER`) com acesso ao `DB_NAME`, e o Django conecta com ele. Não use `root`. |
| `DB_PASSWORD` | `troque_esta_senha_app` | Senha do `DB_USER` (`MYSQL_PASSWORD`). |
| `DB_HOST` | `127.0.0.1` | Endereço do MySQL que o Django usa. Deixe `127.0.0.1`, porque o container publica a porta na própria máquina. |
| `DB_PORT` | `3306` | Porta que o Django usa. Deve ser a mesma porta publicada no `docker-compose.yml`, que é a `3306`. |
| `DB_ROOT_PASSWORD` | `troque_esta_senha_root` | Senha do `root` do MySQL dentro do container (`MYSQL_ROOT_PASSWORD`). O Django não usa, mas ela é usada no backup com `mysqldump`. |

Atenção: o MySQL só lê `DB_NAME`, `DB_USER`, `DB_PASSWORD` e `DB_ROOT_PASSWORD` **na primeira vez** que o volume é criado. Se você trocar a senha no `.env` depois, o banco continua com a senha antiga (veja [Problemas comuns](#problemas-comuns)).

### 3. Subir o MySQL com Docker

```bash
docker compose up -d db
```

Isso sobe o serviço `db` (container `mysql_db`, imagem `mysql:8.0`) na porta `3306`, com os dados guardados no volume `mysql80_data`.

Na primeira vez o MySQL demora um pouco para criar o banco. Para conferir se está pronto:

```bash
docker compose ps
```

A coluna `STATUS` deve mostrar `(healthy)`. Para ter certeza, veja o log e espere a mensagem `ready for connections` com `port: 3306`:

```bash
docker compose logs db
```

Também dá para testar o login com o usuário da aplicação. O comando usa as variáveis de dentro do container, então a senha não aparece no terminal:

```bash
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u "$MYSQL_USER" -e "SELECT DATABASE(), VERSION();" "$MYSQL_DATABASE"'
```

### 4. Criar o ambiente virtual e instalar as dependências

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se o PowerShell bloquear o `Activate.ps1`, rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo. No Prompt de Comando (cmd), o comando é `venv\Scripts\activate.bat`.

### 5. Criar as tabelas, o usuário admin e carregar os dados de exemplo

Com o venv ativo e o MySQL pronto:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py loaddata dados_iniciais
python manage.py runserver
```

- `migrate` cria as tabelas a partir das migrations de `transportadora/migrations/`.
- `createsuperuser` cria o login do painel `/admin/`. O usuário não fica na fixture para não versionar senha.
- `loaddata dados_iniciais` carrega a fixture `transportadora/fixtures/dados_iniciais.json` (veja [Dados de exemplo](#dados-de-exemplo-fixture)).
- `runserver` sobe a API em `http://127.0.0.1:8000/`.

### 6. Conferir se funcionou

| URL | O que deve aparecer |
| --- | --- |
| `http://127.0.0.1:8000/api/` | Página do DRF com a lista de recursos (`entregas`, `clientes`, `motoristas`, `rotas`, `veiculos`, `historico-status`) |
| `http://127.0.0.1:8000/api/entregas/` | Lista das 12 entregas da fixture |
| `http://127.0.0.1:8000/api/entregas/resumo/` | Totais por status, soma do frete, média de peso e atrasadas |
| `http://127.0.0.1:8000/api/clientes/` | Lista dos 5 clientes da fixture |
| `http://127.0.0.1:8000/admin/` | Tela de login do painel administrativo |

## Problemas comuns

### Porta 3306 ocupada

Ao rodar `docker compose up -d db` aparece algo como `port is already allocated` ou `address already in use`. Isso quer dizer que outro MySQL (instalado direto na máquina) já está usando a porta 3306.

Para descobrir quem está usando:

```bash
# Linux
sudo ss -ltnp | grep 3306
```

```powershell
# Windows
netstat -ano | findstr :3306
```

Solução: pare o MySQL local enquanto usa o projeto.

```bash
# Ubuntu/Debian
sudo systemctl stop mysql
# Fedora
sudo systemctl stop mysqld
```

No Windows, abra `services.msc` e pare o serviço do MySQL (normalmente `MySQL80`).

Mudar só o `DB_PORT` no `.env` não resolve, porque a porta `3306:3306` está fixa no `docker-compose.yml`.

Se a porta ocupada for a `8000` (do `runserver`), use outra: `python manage.py runserver 8001`.

### Banco ainda iniciando

Se o `migrate` for rodado logo depois do `docker compose up`, pode aparecer `(2002, "Can't connect to MySQL server on '127.0.0.1' ...")` ou `Lost connection to MySQL server`. O container subiu, mas o MySQL ainda está criando o banco. Espere o `(healthy)` no `docker compose ps` e o `ready for connections` no `docker compose logs db`, e rode de novo.

### Acesso negado (1045 Access denied)

Normalmente acontece quando o `.env` foi alterado depois que o volume já existia, porque o MySQL continua com o usuário e a senha da primeira vez. Volte o `.env` para os valores usados na primeira vez. Recriar o volume também resolve, mas **apaga todos os dados do banco**, então faça um [backup](#backup-e-restauração-com-mysqldump) antes e combine com o grupo.

### Erro ao instalar o `mysqlclient`

No Linux, se faltarem as bibliotecas de sistema, o `pip install -r requirements.txt` para com:

```
Exception: Can not find valid pkg-config name.
error: subprocess-exited-with-error
```

Instale os pacotes da seção [Pré-requisitos](#pré-requisitos) da sua distribuição e rode o `pip install -r requirements.txt` de novo, com o venv ativo.

No Windows, esse erro aparece quando a versão do Python não tem wheel pronta (por exemplo, Python 32 bits ou uma versão fora de 3.12 a 3.14). Instale um Python 64 bits de 3.12 a 3.14 e recrie o venv.

### Docker sem permissão no Linux

`permission denied while trying to connect to the docker API at unix:///var/run/docker.sock` quer dizer que o seu usuário não está no grupo `docker`:

```bash
sudo usermod -aG docker $USER
```

Depois faça logout e login de novo.

Se a mensagem for `failed to connect to the docker API at unix:///home/<usuario>/.docker/desktop/docker.sock`, o Docker está usando o contexto do Docker Desktop, mas ele está desligado. Abra o Docker Desktop ou volte para o Docker do sistema com `docker context use default`.

## Estrutura do projeto

| Arquivo | Função |
| --- | --- |
| `docker-compose.yml` | Serviço `db` com MySQL 8.0, volume persistente `mysql80_data`, charset `utf8mb4` e healthcheck |
| `.env.example` | Nomes das variáveis necessárias para Docker Compose e Django |
| `config/settings.py` | Configurações do Django (apps, MySQL lido do `.env`, idioma `pt-br`, fuso `America/Sao_Paulo`) |
| `config/urls.py` | Rotas principais: `/admin/` e `/api/` |
| `transportadora/models.py` | Modelos `Cliente`, `Motorista`, `Rota`, `Veiculo`, `Entrega` e `HistoricoStatus` |
| `transportadora/serializers.py` | Serializers de todos os modelos e validações dos campos |
| `transportadora/regras.py` | Fluxo de status permitido |
| `transportadora/views.py` | ViewSets de todos os modelos (CRUD, filtros, 409 ao excluir com entregas vinculadas, `atualizar_status`) e a view do `resumo` |
| `transportadora/urls.py` | Registro das rotas com o `DefaultRouter` e a rota `entregas/resumo/` |
| `transportadora/admin.py` | Registro dos modelos no painel admin |
| `transportadora/fixtures/dados_iniciais.json` | Dados de exemplo para carregar com `loaddata` |
| `transportadora/tests.py` | Testes automatizados |
| `docs/guia-dbeaver.md` | Como conectar no banco pelo DBeaver e tirar os prints |
| `docs/roteiro-apresentacao.md` | Roteiro da apresentação do grupo |

## Modelagem do banco

### Diagrama ER

Tipos como o Django cria no MySQL. PK = chave primária, FK = chave estrangeira, UK = valor único.

```mermaid
erDiagram
    CLIENTE |o--o{ ENTREGA : "possui"
    MOTORISTA |o--o{ ENTREGA : "conduz"
    VEICULO |o--o{ ENTREGA : "transporta"
    ROTA ||--o{ ENTREGA : "define"
    ENTREGA ||--o{ HISTORICOSTATUS : "registra"

    CLIENTE {
        int id PK
        varchar nome "max 150"
        varchar cpf_cnpj UK "max 18"
        varchar email UK "max 254"
        varchar telefone "max 20"
        varchar cidade "max 100"
        datetime criado_em "automatico"
    }
    MOTORISTA {
        int id PK
        varchar nome "max 120"
        varchar cnh UK "11 digitos"
        varchar categoria_cnh "B, C, D ou E"
        boolean ativo "padrao true"
    }
    ROTA {
        int id PK
        varchar nome "max 100"
        varchar cidade_origem "max 80"
        varchar cidade_destino "max 80"
        decimal distancia_km "7,1"
    }
    VEICULO {
        int id PK
        varchar placa UK "max 10"
        varchar modelo "max 100"
        varchar marca "max 80"
        int ano "positivo"
        decimal capacidade_kg "8,2"
        datetime criado_em "automatico"
    }
    ENTREGA {
        int id PK
        varchar codigo_rastreio UK "max 50"
        varchar destinatario "max 150"
        varchar cidade_destino "max 100"
        decimal peso_kg "5,2"
        decimal valor_frete "10,2"
        varchar status "padrao postado"
        date previsao_entrega
        datetime criado_em "automatico"
        int cliente_id FK "pode ser nulo"
        int motorista_id FK "pode ser nulo"
        int rota_id FK "obrigatorio"
        int veiculo_id FK "pode ser nulo"
    }
    HISTORICOSTATUS {
        int id PK
        int entrega_id FK "obrigatorio"
        varchar status_anterior "max 20"
        varchar status_novo "max 20"
        datetime data_hora "automatico"
        varchar observacao "max 200, opcional"
    }
```

Como ler as cardinalidades:

- `CLIENTE |o--o{ ENTREGA`: um cliente tem zero ou várias entregas; uma entrega tem zero ou um cliente (o campo pode ficar vazio). O mesmo vale para `MOTORISTA` e `VEICULO`.
- `ROTA ||--o{ ENTREGA`: uma rota tem zero ou várias entregas; toda entrega tem exatamente uma rota.
- `ENTREGA ||--o{ HISTORICOSTATUS`: uma entrega tem zero ou vários registros de histórico; cada registro pertence a exatamente uma entrega.

No MySQL, as tabelas ficam com o prefixo do app: `transportadora_cliente`, `transportadora_motorista`, `transportadora_rota`, `transportadora_veiculo`, `transportadora_entrega` e `transportadora_historicostatus`.

### Entidades

#### `Cliente`

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | inteiro | Gerado automaticamente |
| `nome` | texto (até 150) | Obrigatório |
| `cpf_cnpj` | texto (até 18) | Obrigatório e único |
| `email` | e-mail | Obrigatório e único |
| `telefone` | texto (até 20) | Obrigatório |
| `cidade` | texto (até 100) | Obrigatório |
| `criado_em` | data e hora | Preenchido automaticamente |

Relacionamento: um cliente pode ter várias entregas (`cliente.entregas`). Listagem ordenada por `nome`.

#### `Motorista`

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | inteiro | Gerado automaticamente |
| `nome` | texto (até 120) | Obrigatório |
| `cnh` | texto (11) | Obrigatório e único; a API só aceita exatamente 11 dígitos |
| `categoria_cnh` | texto (1) | `B`, `C`, `D` ou `E` |
| `ativo` | verdadeiro/falso | Padrão `true` |

Relacionamento: um motorista pode fazer várias entregas (`motorista.entregas`). Listagem ordenada por `nome`.

#### `Rota`

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | inteiro | Gerado automaticamente |
| `nome` | texto (até 100) | Obrigatório |
| `cidade_origem` | texto (até 80) | Obrigatório |
| `cidade_destino` | texto (até 80) | Obrigatório |
| `distancia_km` | decimal (7 dígitos, 1 casa) | Obrigatório; a API exige valor maior que 0 |

Relacionamento: uma rota pode ser usada por várias entregas (`rota.entregas`). Listagem ordenada por `nome`.

#### `Veiculo`

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | inteiro | Gerado automaticamente |
| `placa` | texto (até 10) | Obrigatório e único; a API exige pelo menos 7 caracteres e salva em maiúsculas |
| `modelo` | texto (até 100) | Obrigatório |
| `marca` | texto (até 80) | Obrigatório |
| `ano` | inteiro positivo | Obrigatório |
| `capacidade_kg` | decimal (8 dígitos, 2 casas) | Obrigatório; a API exige valor maior que 0 |
| `criado_em` | data e hora | Preenchido automaticamente |

Relacionamento: um veículo pode ser usado em várias entregas (`veiculo.entregas`). Listagem ordenada por `placa`.

#### `Entrega`

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | inteiro | Gerado automaticamente |
| `codigo_rastreio` | texto (até 50) | Obrigatório, único, mínimo de 4 caracteres. Espaços nas pontas são removidos e o texto é salvo em maiúsculas |
| `destinatario` | texto (até 150) | Obrigatório |
| `cidade_destino` | texto (até 100) | Obrigatório |
| `peso_kg` | decimal (2 casas) | Obrigatório, maior que 0 e no máximo 100 |
| `valor_frete` | decimal (2 casas) | Obrigatório, não pode ser negativo |
| `status` | texto | `postado` (padrão), `em_transito`, `entregue` ou `devolvido` |
| `previsao_entrega` | data (`AAAA-MM-DD`) | Obrigatório |
| `criado_em` | data e hora | Preenchido automaticamente |
| `cliente` | FK para `Cliente` | Opcional |
| `motorista` | FK para `Motorista` | Opcional |
| `rota` | FK para `Rota` | Obrigatória |
| `veiculo` | FK para `Veiculo` | Opcional |

Relacionamento: uma entrega tem vários registros de histórico (`entrega.historico_status`). A listagem vem ordenada da entrega mais recente para a mais antiga.

#### `HistoricoStatus`

| Campo | Tipo | Regras |
| --- | --- | --- |
| `id` | inteiro | Gerado automaticamente |
| `entrega` | FK para `Entrega` | Obrigatória |
| `status_anterior` | texto (até 20) | Preenchido pela API |
| `status_novo` | texto (até 20) | Preenchido pela API |
| `data_hora` | data e hora | Preenchido automaticamente |
| `observacao` | texto (até 200) | Opcional |

Esse modelo não é cadastrado direto: cada chamada válida de `atualizar_status` cria um registro. Na API (`/api/historico-status/`) e no admin ele é somente leitura. Listagem ordenada do mais recente para o mais antigo.

### Chaves estrangeiras

| FK | De → Para | `related_name` | `on_delete` | Motivo |
| --- | --- | --- | --- | --- |
| `Entrega.cliente` | `Entrega` → `Cliente` | `entregas` | `PROTECT` | A entrega é registro do serviço prestado e de cobrança. Não faz sentido apagar um cliente e perder (ou deixar sem dono) as entregas dele. Para excluir o cliente, antes é preciso tratar as entregas. A API responde `409 Conflict` nesse caso. |
| `Entrega.motorista` | `Entrega` → `Motorista` | `entregas` | `SET_NULL` | Motoristas entram e saem da empresa, mas a entrega continua existindo. Ao apagar o motorista, a entrega fica sem motorista (`null`) e o histórico é mantido. Por isso o campo aceita nulo. |
| `Entrega.rota` | `Entrega` → `Rota` | `entregas` | `PROTECT` | Toda entrega precisa de uma rota (campo obrigatório, sem `null`). Apagar a rota deixaria entregas sem trajeto, então o banco impede. A API responde `409 Conflict`. |
| `Entrega.veiculo` | `Entrega` → `Veiculo` | `entregas` | `SET_NULL` | Um veículo pode ser vendido ou sair da frota. A entrega é preservada e fica sem veículo (`null`). |
| `HistoricoStatus.entrega` | `HistoricoStatus` → `Entrega` | `historico_status` | `CASCADE` | O histórico só existe por causa da entrega. Se a entrega for apagada, os registros de histórico dela são apagados junto. |

Observação: o motorista e o veículo podem ser apagados mesmo com entregas (só perdem o vínculo). O cliente e a rota não podem ser apagados enquanto tiverem entregas.

## Dados de exemplo (fixture)

O arquivo [`transportadora/fixtures/dados_iniciais.json`](transportadora/fixtures/dados_iniciais.json) tem dados fictícios para testar a API e a apresentação:

| Modelo | Quantidade | Detalhes |
| --- | --- | --- |
| `Cliente` | 5 | Pessoas físicas e empresas de São Luís, Teresina, Imperatriz, Belém e Fortaleza |
| `Motorista` | 4 | Categorias `B`, `C`, `D` e `E`; um inativo (`ativo=false`) |
| `Rota` | 4 | Saindo de São Luís e de Teresina |
| `Veiculo` | 4 | Placas `TRA1A01` a `TRA4D04` |
| `Entrega` | 12 | 4 `postado`, 4 `em_transito`, 2 `entregue`, 2 `devolvido`; algumas sem cliente, motorista ou veículo |
| `HistoricoStatus` | 12 | Uma linha para cada mudança de status das entregas que não estão em `postado` |

Para carregar (com o venv ativo e depois do `migrate`):

```bash
python manage.py loaddata dados_iniciais
```

A saída esperada é `Installed 41 object(s) from 1 fixture(s)`.

Alguns cuidados:

- A fixture usa IDs fixos (`pk`). Rodar o `loaddata` de novo não duplica nada, só regrava os mesmos registros com os valores do arquivo.
- O `loaddata` grava direto no banco, sem passar pelas validações dos serializers. Por isso os dados já foram montados respeitando as regras da API (peso até 100 kg, CNH com 11 dígitos, placa em maiúsculas etc.).
- Se o banco já tiver entregas cadastradas à mão com os mesmos códigos de rastreio, o `loaddata` falha por causa do campo único.
- Quatro entregas têm previsão para o começo de dezembro de 2026 e não foram finalizadas, então aparecem como `atrasadas` no `/resumo/`. As outras têm previsão para janeiro de 2027. Como o cálculo usa a data de hoje, esse número muda com o tempo.

Exemplos para testar com a fixture carregada:

| Requisição | Resultado esperado |
| --- | --- |
| `GET /api/entregas/?status=em_transito` | 4 entregas |
| `GET /api/entregas/?cidade_destino=bel` | 3 entregas para Belém |
| `GET /api/entregas/?rota=2` | 3 entregas da rota São Luís - Imperatriz |
| `GET /api/entregas/?cliente=3&status=postado` | 1 entrega (`TR20260003BR`) |
| `GET /api/entregas/resumo/?cidade_destino=teresina` | Resumo só das 4 entregas para Teresina |
| `GET /api/motoristas/?ativo=false` | 1 motorista |
| `GET /api/historico-status/?entrega=9` | 2 registros da entrega 9 |
| `POST /api/entregas/9/atualizar_status/` com `{"status": "devolvido"}` | `409`, a entrega 9 já está `entregue` |
| `POST /api/entregas/1/atualizar_status/` com `{"status": "entregue"}` | `400`, não pode pular de `postado` para `entregue` |
| `DELETE /api/clientes/1/` | `409`, o cliente tem entregas |

## Backup e restauração com mysqldump

Os comandos rodam o `mysqldump` dentro do container `mysql_db`, usando as variáveis que o próprio container recebeu do `.env` (`MYSQL_DATABASE`, `MYSQL_ROOT_PASSWORD`). Assim a senha não fica escrita no comando nem no histórico do terminal. Os comandos são iguais no Linux e no Windows (PowerShell).

O arquivo `.sql` gerado tem todos os dados do banco. Salve fora da pasta do projeto (os exemplos salvam em `../backup_transportadora.sql`, uma pasta acima) e **não envie o dump para o Git**.

### Exportar

```bash
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -u root --single-transaction --no-tablespaces "$MYSQL_DATABASE" > /tmp/backup.sql'
docker cp mysql_db:/tmp/backup.sql ../backup_transportadora.sql
```

- O primeiro comando gera o dump dentro do container.
- `--single-transaction` exporta uma "foto" consistente das tabelas InnoDB sem travar o banco.
- O dump é gerado sem `CREATE DATABASE`, então pode ser restaurado em um banco com outro nome.
- O segundo comando copia o arquivo do container para a sua máquina. Copiar com `docker cp` evita problema de codificação no redirecionamento `>` do PowerShell.

### Restaurar em um banco separado (para testar o backup)

Assim o banco principal não é alterado:

```bash
docker cp ../backup_transportadora.sql mysql_db:/tmp/backup.sql
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root -e "CREATE DATABASE transportadora_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"'
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root transportadora_restore < /tmp/backup.sql'
```

Para conferir se os dados vieram:

```bash
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root -e "SELECT COUNT(*) AS entregas FROM transportadora_restore.transportadora_entrega;"'
```

O número deve ser igual ao do banco principal (12 se só a fixture estiver carregada).

Para apagar o banco de teste depois: `DROP DATABASE transportadora_restore;`. Confira o nome antes de rodar.

### Restaurar no banco principal

Só faça isso se quiser voltar o banco para o estado do backup. As tabelas que estão no dump são apagadas e recriadas, então os dados atuais delas são perdidos.

```bash
docker cp ../backup_transportadora.sql mysql_db:/tmp/backup.sql
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root "$MYSQL_DATABASE" < /tmp/backup.sql'
```

## Fluxo de status

```
postado ──► em_transito ──► entregue
                      └───► devolvido
```

- Só é possível avançar uma etapa por vez (não dá para ir de `postado` direto para `entregue`).
- `entregue` e `devolvido` são status **finalizados**: depois deles, o status não pode mais ser alterado.
- A mudança de status deve ser feita pela rota `atualizar_status`, que aplica essas regras e registra cada transição em `HistoricoStatus`.

## Endpoints

| Método | Rota | Descrição | Sucesso |
| --- | --- | --- | --- |
| GET | `/api/entregas/` | Lista as entregas | 200 |
| POST | `/api/entregas/` | Cadastra uma entrega | 201 |
| GET | `/api/entregas/{id}/` | Detalha uma entrega | 200 |
| PUT | `/api/entregas/{id}/` | Atualiza todos os campos | 200 |
| PATCH | `/api/entregas/{id}/` | Atualiza alguns campos | 200 |
| DELETE | `/api/entregas/{id}/` | Exclui uma entrega | 204 |
| POST | `/api/entregas/{id}/atualizar_status/` | Avança o status seguindo o fluxo | 200 |
| GET | `/api/entregas/resumo/` | Resumo geral das entregas | 200 |
| — | `/admin/` | Painel administrativo do Django | — |

### Filtros da listagem

A listagem e o resumo aceitam os filtros abaixo, que podem ser combinados:

| Parâmetro | Exemplo | Comportamento |
| --- | --- | --- |
| `status` | `/api/entregas/?status=em_transito` | Valor exato do status |
| `cidade_destino` | `/api/entregas/?cidade_destino=luis` | Busca parcial, sem diferenciar maiúsculas e minúsculas |

## Exemplos de requisição e resposta (JSON)

### 1. Cadastrar uma entrega — `POST /api/entregas/`

Requisição (`rota` é obrigatória; `motorista` é opcional; se `status` não for enviado, começa como `postado`):

Cadastre a rota no painel `/admin/` e use seu ID no campo `rota`.

```json
{
  "codigo_rastreio": "TR20260001BR",
  "destinatario": "Maria Silva",
  "cidade_destino": "São Luís",
  "peso_kg": "2.50",
  "valor_frete": "35.90",
  "previsao_entrega": "2026-12-15",
  "motorista": null,
  "rota": 1
}
```

Resposta `201 Created`:

```json
{
  "id": 1,
  "codigo_rastreio": "TR20260001BR",
  "destinatario": "Maria Silva",
  "cidade_destino": "São Luís",
  "peso_kg": "2.50",
  "valor_frete": "35.90",
  "status": "postado",
  "previsao_entrega": "2026-12-15",
  "criado_em": "2026-12-04T17:00:00-03:00",
  "cliente": null,
  "motorista": null,
  "veiculo": null,
  "rota": 1
}
```

Resposta `400 Bad Request` (exemplo com peso e frete inválidos):

```json
{
  "peso_kg": ["O peso deve ser maior que 0 kg e no máximo 100 kg."],
  "valor_frete": ["O valor do frete não pode ser negativo."]
}
```

### 2. Listar entregas — `GET /api/entregas/`

Resposta `200 OK`:

```json
[
  {
    "id": 1,
    "codigo_rastreio": "TR20260001BR",
    "destinatario": "Maria Silva",
    "cidade_destino": "São Luís",
    "peso_kg": "2.50",
    "valor_frete": "35.90",
    "status": "postado",
    "previsao_entrega": "2026-12-15",
    "criado_em": "2026-12-04T17:00:00-03:00",
    "cliente": null,
    "motorista": null,
    "veiculo": null,
    "rota": 1
  }
]
```

### 3. Detalhar, editar e excluir — `/api/entregas/{id}/`

`PATCH /api/entregas/1/` com:

```json
{ "cidade_destino": "Imperatriz" }
```

Resposta `200 OK`: a entrega completa com o campo alterado.

`DELETE /api/entregas/1/`: resposta `204 No Content`, sem corpo.

ID inexistente (em GET, PUT, PATCH, DELETE ou `atualizar_status`): resposta `404 Not Found`, com a mensagem de erro no campo `detail`:

```json
{ "detail": "<mensagem de não encontrado>" }
```

### 4. Atualizar o status — `POST /api/entregas/{id}/atualizar_status/`

Requisição:

```json
{ "status": "em_transito", "observacao": "Saiu para a rota" }
```

`observacao` é opcional. Cada transição válida cria um registro em `HistoricoStatus`; status inválido ou transição não permitida não cria histórico.

Resposta `200 OK`: a entrega completa com o novo status.

```json
{
  "id": 1,
  "codigo_rastreio": "TR20260001BR",
  "status": "em_transito",
  "...": "demais campos"
}
```

Resposta `400 Bad Request` — transição fora do fluxo (ex.: `postado` → `entregue`):

```json
{
  "detail": "Transição inválida: \"postado\" -> \"entregue\". A partir de \"postado\" só é permitido ir para: em_transito.",
  "status_atual": "postado",
  "transicoes_permitidas": ["em_transito"]
}
```

Resposta `400 Bad Request` — campo `status` ausente ou com valor inexistente:

```json
{
  "detail": "Status \"perdido\" não existe.",
  "status_validos": ["postado", "em_transito", "entregue", "devolvido"]
}
```

Resposta `409 Conflict` — entrega já finalizada:

```json
{
  "detail": "A entrega já está finalizada com status \"entregue\" e não pode mais ter o status alterado.",
  "status_atual": "entregue"
}
```

### 5. Resumo — `GET /api/entregas/resumo/`

Resposta `200 OK`:

```json
{
  "total": 4,
  "por_status": {
    "postado": 1,
    "em_transito": 2,
    "entregue": 1,
    "devolvido": 0
  },
  "soma_valor_frete": 75.5,
  "media_peso_kg": 3.0,
  "atrasadas": 2,
  "data_referencia": "2026-12-04"
}
```

- `atrasadas`: entregas com `previsao_entrega` anterior a hoje que ainda não estão `entregue` ou `devolvido`.
- `data_referencia`: a data de hoje, usada no cálculo de atrasos.
- Os filtros `status` e `cidade_destino` também valem aqui (ex.: `/api/entregas/resumo/?cidade_destino=teresina`).
## Como rodar os testes

Com o ambiente virtual ativo, execute:

```bash
python manage.py test
```

Para ver o nome de cada teste:

```bash
python manage.py test transportadora -v 2
```

Os testes ficam em `transportadora/tests.py` e cobrem:

- **Modelo:** criação, status padrão `postado`, texto de exibição e ordenação.
- **Regras de status:** transições válidas e inválidas e status finalizados.
- **CRUD:** listar (200), criar (201), detalhar (200), PUT e PATCH (200), excluir (204), ID inexistente (404), código duplicado e campos obrigatórios (400).
- **Validações:** limites de peso, frete negativo, código de rastreio curto e normalização do código.
- **Filtros:** por status, por cidade (parcial e sem diferenciar maiúsculas) e combinados.
- **atualizar_status:** transições válidas (200), pular etapa, status ausente ou inexistente (400), entrega finalizada (409) e ID inexistente (404).
- **resumo:** base vazia, totais, contagem por status, soma do frete, média de peso, atrasadas e uso de filtros.


## Prints do DBeaver

O passo a passo da conexão está em [`docs/guia-dbeaver.md`](docs/guia-dbeaver.md).

Conexão já registrada pelo grupo:

![Conexão do DBeaver com o MySQL](docs/conexao_dbeaver.png)

<!-- Descomentar cada linha quando o arquivo correspondente for adicionado em docs/img/

### Configuração da conexão
![Configuração da conexão no DBeaver](docs/img/dbeaver-01-conexao.png)

### Propriedade allowPublicKeyRetrieval
![Driver properties com allowPublicKeyRetrieval](docs/img/dbeaver-02-driver-properties.png)

### Teste de conexão
![Teste de conexão com sucesso](docs/img/dbeaver-03-teste-conexao.png)

### Tabelas do banco
![Tabelas do app transportadora](docs/img/dbeaver-04-tabelas.png)

### Dados da tabela de entregas
![Dados da tabela transportadora_entrega](docs/img/dbeaver-05-dados-entrega.png)

### Diagrama ER gerado pelo DBeaver
![Diagrama ER no DBeaver](docs/img/dbeaver-06-diagrama-er.png)

### Banco restaurado pelo mysqldump
![Banco transportadora_restore no DBeaver](docs/img/dbeaver-07-restore.png)

-->
