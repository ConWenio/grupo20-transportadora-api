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
git clone <url-do-repositorio>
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
| `transportadora/admin.py` | Registro dos quatro modelos no painel admin |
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
| `motorista` | chave estrangeira | Opcional; protege o motorista enquanto houver entregas associadas |
| `veiculo` | chave estrangeira | Opcional; ao remover o veículo, preserva a entrega e limpa a referência |

A listagem vem ordenada da entrega mais recente para a mais antiga.

## Modelagem da Entrega 2

### Diagrama ER

```mermaid
erDiagram
    CLIENTE o|--o{ ENTREGA : atende
    MOTORISTA o|--o{ ENTREGA : transporta
    VEICULO o|--o{ ENTREGA : utilizado_em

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
        string cpf UK
        string cnh UK
        string telefone
        boolean ativo
        datetime criado_em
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
        int veiculo_id FK
    }
```

### Entidades e relacionamentos

| Entidade | Campos próprios | Campos únicos |
| --- | --- | --- |
| `Cliente` | `nome`, `cpf_cnpj`, `email`, `telefone`, `cidade`, `criado_em` | `cpf_cnpj`, `email` |
| `Motorista` | `nome`, `cpf`, `cnh`, `telefone`, `ativo`, `criado_em` | `cpf`, `cnh` |
| `Veiculo` | `placa`, `modelo`, `marca`, `ano`, `capacidade_kg`, `criado_em` | `placa` |

| Relação | Campo em `Entrega` | `on_delete` | Motivo |
| --- | --- | --- | --- |
| Um cliente pode ter várias entregas | `cliente` | `PROTECT` | Evita apagar o cadastro do cliente enquanto houver entregas associadas. |
| Um motorista pode realizar várias entregas | `motorista` | `PROTECT` | Mantém o histórico e impede apagar um motorista referenciado. |
| Um veículo pode ser usado em várias entregas | `veiculo` | `SET_NULL` | Preserva o histórico da entrega quando o veículo é removido. |

As três entidades novas estão disponíveis no painel `/admin/`. As rotas REST atualmente implementadas continuam sendo as de `Entrega`, descritas na tabela de endpoints abaixo.

## Fluxo de status

```
postado ──► em_transito ──► entregue
                      └───► devolvido
```

- Só é possível avançar uma etapa por vez (não dá para ir de `postado` direto para `entregue`).
- `entregue` e `devolvido` são status **finalizados**: depois deles, o status não pode mais ser alterado.
- A mudança de status deve ser feita pela rota `atualizar_status`, que aplica essas regras.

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

Requisição (`status` é opcional; se não for enviado, a entrega começa como `postado`):

```json
{
  "codigo_rastreio": "TR20260001BR",
  "destinatario": "Maria Silva",
  "cidade_destino": "São Luís",
  "peso_kg": "2.50",
  "valor_frete": "35.90",
  "previsao_entrega": "2026-12-15"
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
  "criado_em": "2026-12-04T17:00:00-03:00"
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
    "criado_em": "2026-12-04T17:00:00-03:00"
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
{ "status": "em_transito" }
```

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
Exemplos de Requisição e Resposta (JSON)
Nota: Os caminhos finais das rotas serão confirmados após a integração das views/urls.

1. Cadastrar uma nova entrega (POST /api/entregas/)
   Requisição:
   {
   "codigo_rastreio": "TR20260001BR",
   "destinatario": "Maria Silva",
   "cidade_destino": "São Luís",
   "peso_kg": "2.50",
   "valor_frete": "35.90",
   "status": "postado",
   "previsao_entrega": "2026-12-15"
   }

Resposta esperada (201 Created):
{
"id": 1,
"codigo_rastreio": "TR20260001BR",
"destinatario": "Maria Silva",
"cidade_destino": "São Luís",
"peso_kg": "2.50",
"valor_frete": "35.90",
"status": "postado",
"previsao_entrega": "2026-12-15",
"criado_em": "2026-12-04T17:00:00-03:00"
}

2. Listar entregas (GET /api/entregas/)
   Resposta esperada (200 OK):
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
   "criado_em": "2026-12-04T17:00:00-03:00"
   }
   ]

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
