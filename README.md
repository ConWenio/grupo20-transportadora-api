# grupo20-transportadora-api

API REST para cadastro e acompanhamento de entregas de uma transportadora. Ela permite cadastrar, consultar, editar e excluir entregas, filtrar a listagem, avançar o status de cada entrega seguindo um fluxo definido e obter um resumo geral com totais e atrasos.

## Tecnologias

- Python 3
- Django 5.2
- Django REST Framework 3.18
- MySQL 8.0 em Docker Compose
- Charset `utf8mb4`

As versões exatas estão em [`requirements.txt`](requirements.txt).

## Como instalar e rodar

```bash
# 1. Clonar o repositório e entrar na pasta
git clone <https://github.com/ConWenio/grupo20-transportadora-api>
cd grupo20-transportadora-api

# 2. Criar o arquivo de ambiente a partir do exemplo e trocar os placeholders
# Windows PowerShell:
Copy-Item .env.example .env
# Linux/macOS:
cp .env.example .env

# 3. Subir o banco MySQL em Docker e aguardar status healthy
docker compose up -d db
docker compose ps

# 4. Criar e ativar o ambiente virtual
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 5. Instalar as dependências
pip install -r requirements.txt

# 6. Criar as tabelas do banco
python manage.py migrate

# 7. Criar um usuário para acessar o painel /admin/
python manage.py createsuperuser

# 8. Subir o servidor
python manage.py runserver
```

O arquivo `.env.example` contém apenas valores de exemplo. Configure valores próprios em `.env`, que não deve ser enviado ao Git. O usuário da aplicação (`DB_USER`) é separado do usuário root do MySQL.

A API fica disponível em `http://127.0.0.1:8000/api/`. Pelo navegador, o DRF mostra uma interface navegável onde é possível testar as rotas.

## Estrutura do projeto

| Arquivo | Função |
| --- | --- |
| `docker-compose.yml` | Serviço MySQL 8.0, volume persistente, charset `utf8mb4` e healthcheck |
| `.env.example` | Nomes das variáveis necessárias para Docker Compose e Django |
| `config/settings.py` | Configurações do Django (apps, MySQL, idioma `pt-br`, fuso `America/Sao_Paulo`) |
| `config/urls.py` | Rotas principais: `/admin/` e `/api/` |
| `transportadora/models.py` | Modelos `Entrega`, `Cliente`, `Motorista` e `Veiculo` |
| `transportadora/serializers.py` | `EntregaSerializer` e as validações dos campos |
| `transportadora/regras.py` | Fluxo de status permitido |
| `transportadora/views.py` | `EntregaViewSet` (CRUD, filtros, `atualizar_status` e `resumo`) |
| `transportadora/urls.py` | Registro das rotas com o `DefaultRouter` |
| `transportadora/admin.py` | Registro dos modelos no painel admin |
| `transportadora/tests.py` | Testes automatizados |

## Modelo `Entrega`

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
| `cliente` | chave estrangeira | Opcional; protege o cliente enquanto houver entregas associadas |
| `motorista` | chave estrangeira | Opcional; ao remover o motorista, limpa a referência e preserva a entrega |
| `rota` | chave estrangeira | Obrigatória; impede remover uma rota usada por entregas |
| `veiculo` | chave estrangeira | Opcional; ao remover o veículo, preserva a entrega e limpa a referência |

A listagem vem ordenada da entrega mais recente para a mais antiga.

## Modelagem da Entrega 2

### Diagrama ER

```mermaid
erDiagram
    CLIENTE o|--o{ ENTREGA : atende
    MOTORISTA o|--o{ ENTREGA : conduz
    ROTA ||--o{ ENTREGA : define
    VEICULO o|--o{ ENTREGA : utilizado_em
    ENTREGA ||--o{ HISTORICOSTATUS : registra

    CLIENTE {
        int id PK
        string nome
        string cpf_cnpj UK
        string email UK
        string telefone
        string cidade
        datetime criado_em
    }
    MOTORISTA {
        int id PK
        string nome
        string cnh UK
        string categoria_cnh
        boolean ativo
    }
    ROTA {
        int id PK
        string nome
        string cidade_origem
        string cidade_destino
        decimal distancia_km
    }
    VEICULO {
        int id PK
        string placa UK
        string modelo
        string marca
        int ano
        decimal capacidade_kg
        datetime criado_em
    }
    ENTREGA {
        int id PK
        string codigo_rastreio UK
        string destinatario
        string cidade_destino
        decimal peso_kg
        decimal valor_frete
        string status
        date previsao_entrega
        datetime criado_em
        int cliente_id FK
        int motorista_id FK
        int rota_id FK
        int veiculo_id FK
    }
    HISTORICOSTATUS {
        int id PK
        string status_anterior
        string status_novo
        datetime data_hora
        string observacao
        int entrega_id FK
    }
```

### Entidades e relacionamentos

| Entidade | Campos próprios | Campos únicos |
| --- | --- | --- |
| `Cliente` | `nome`, `cpf_cnpj`, `email`, `telefone`, `cidade`, `criado_em` | `cpf_cnpj`, `email` |
| `Motorista` | `nome`, `cnh` (11 caracteres), `categoria_cnh` (`B`, `C`, `D` ou `E`), `ativo` | `cnh` |
| `Rota` | `nome`, `cidade_origem`, `cidade_destino`, `distancia_km` (`Decimal(7,1)`) | — |
| `HistoricoStatus` | `status_anterior`, `status_novo`, `data_hora` (automático), `observacao` (opcional) | — |
| `Veiculo` | `placa`, `modelo`, `marca`, `ano`, `capacidade_kg`, `criado_em` | `placa` |

| Relação | Campo em `Entrega` | `on_delete` | Motivo |
| --- | --- | --- | --- |
| Um cliente pode ter várias entregas | `cliente` | `PROTECT` | Evita apagar o cadastro do cliente enquanto houver entregas associadas. |
| Um motorista pode realizar várias entregas | `motorista` | `SET_NULL` | Preserva a entrega e remove a atribuição quando o motorista é apagado. |
| Uma rota pode ser usada por várias entregas | `rota` | `PROTECT` | Impede apagar um trajeto ainda referenciado por entregas. |
| Um veículo pode ser usado em várias entregas | `veiculo` | `SET_NULL` | Preserva o histórico da entrega quando o veículo é removido. |
| Uma entrega pode ter várias mudanças de status | `HistoricoStatus.entrega` | `CASCADE` | Apaga o histórico junto com a entrega à qual pertence. |

`Motorista`, `Rota` e `HistoricoStatus` estão disponíveis no painel `/admin/`. Cada chamada válida de `atualizar_status` registra o status anterior, o novo status, a data e hora e, opcionalmente, uma observação.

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

## Entrega 2:
### Conexão Dbeaver com Mysql
![conexao_dbeaver](docs/conexao_dbeaver.png)
### Novos Endpoints e Filtros por Relacionamento (Entrega 2)

Além de `/api/entregas/`, a API disponibiliza CRUD completo para as demais entidades:

| Rota | Métodos | Descrição |
| :--- | :--- | :--- |
| `/api/clientes/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Cadastro e gestão de clientes (`409 Conflict` ao excluir cliente com entregas) |
| `/api/motoristas/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Cadastro e gestão de motoristas (`?ativo=`, `?categoria_cnh=`) |
| `/api/rotas/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Cadastro e gestão de rotas (`409 Conflict` ao excluir rota com entregas) |
| `/api/veiculos/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Cadastro e gestão de veículos (`?placa=`, `?marca=`) |
| `/api/historico-status/` | `GET` | Consulta somente leitura do histórico de transições (`?entrega=`) |

* **Filtros por FK em `/api/entregas/` e `/api/entregas/resumo/`:** `?cliente=`, `?motorista=`, `?rota=` e `?veiculo=`.

---

## Roteiro da Apresentação

1. **Infraestrutura e Modelagem (Wênio):** Docker Compose com MySQL 8.0 (`utf8mb4`), isolamento de credenciais no `.env` e modelagem relacional com `PROTECT`, `SET_NULL` e `CASCADE`.
2. **API REST, Regras de Negócio e Admin (Luis):** ViewSets e Serializers, validação de FKs, filtros por relacionamento, bloqueio `409 Conflict` (`ProtectedError`), máquina de estados em `/atualizar_status/`, agregação com `annotate` + `Count` em `/resumo/` e configuração completa do `/admin/`.
3. **Documentação e Banco (Clécio):** Instalação via README, diagrama ER em Mermaid, integridade referencial e visualização das tabelas no DBeaver.
4. **Qualidade e Testes (Ludmilla):** Cobertura de testes automatizados, validação dos status codes (`200`, `201`, `204`, `400`, `404`, `405`, `409`) e coleção do Postman.
