# Roteiro da apresentação

Duração total: **[DEFINIR TEMPO]**

## Ordem e proporção sugerida

| Ordem | Quem | Assunto | Proporção do tempo |
| --- | --- | --- | --- |
| 1 | Wenio | Abertura, ambiente (Docker + MySQL), `.env` e modelagem | 20% |
| 2 | Luis | API: serializers, ViewSets, rotas, filtros, 409, admin e `/resumo/` | 30% |
| 3 | Clecio | Documentação: diagrama ER, `on_delete`, fixture, mysqldump e DBeaver | 25% |
| 4 | Ludmilla | Testes, coleção Postman, tabela de endpoints e teste em clone limpo | 20% |
| — | Todos | Perguntas | 5% |

Exemplo: em 20 minutos, isso dá mais ou menos 4, 6, 5, 4 e 1 minuto.

## Preparação (antes da aula)

1. Subir o banco e conferir: `docker compose up -d db` e `docker compose ps` mostrando `(healthy)`.
2. Ativar o venv e rodar `python manage.py migrate` e `python manage.py loaddata dados_iniciais`.
3. Fazer um backup "limpo" logo depois do `loaddata` (comandos na seção de backup do README), salvo em `../backup_transportadora.sql`. Ele serve para voltar o banco ao estado inicial se a demonstração bagunçar os dados.
4. Deixar abertos: terminal com o `runserver`, navegador em `http://127.0.0.1:8000/api/`, Postman com a coleção, DBeaver conectado e o README no GitHub (para mostrar o diagrama).
5. Ter o superusuário criado e testar o login no `/admin/`.
6. Fechar abas e terminais que mostrem senha ou o conteúdo do `.env`.

Observação: o `loaddata` sozinho não "reseta" o banco. Ele volta os registros da fixture ao valor original, mas não apaga entregas e históricos criados durante a demonstração. Para voltar ao zero, restaure o backup limpo no banco principal.

## Falas

### 1. Wenio: ambiente e modelagem

- Apresenta o grupo e o projeto: API REST de uma transportadora, em Django REST Framework com MySQL 8.0.
- Mostra o `docker-compose.yml`: serviço `db`, imagem `mysql:8.0`, porta `3306`, volume `mysql80_data`, charset `utf8mb4` e healthcheck.
- Mostra o `.env.example` e explica que o `.env` real não vai para o Git.
- Mostra o `models.py`: `Cliente`, `Motorista`, `Rota`, `Veiculo`, `Entrega` e `HistoricoStatus`, e as FKs em `Entrega`.
- Mostra rapidamente as migrations.

Demonstração:

```bash
docker compose ps
python manage.py showmigrations transportadora
```

### 2. Luis: API

- Explica serializers e validações (peso até 100 kg, frete não negativo, código de rastreio único e em maiúsculas, CNH com 11 dígitos).
- Mostra os ViewSets e o `DefaultRouter` em `transportadora/urls.py`.
- Explica os filtros, inclusive por FK (`?rota=`, `?cliente=`, `?motorista=`, `?veiculo=`).
- Explica o `/resumo/` com `annotate(Count)` por status e `aggregate`.
- Explica o 409: excluir cliente ou rota com entregas (`PROTECT`) e mudar status de entrega finalizada.

Demonstração (pelo navegador ou Postman):

| Requisição | Resultado esperado |
| --- | --- |
| `GET /api/entregas/?status=em_transito` | 4 entregas |
| `GET /api/entregas/?rota=2` | 3 entregas |
| `GET /api/entregas/resumo/` | total 12, por status 4/4/2/2 |
| `POST /api/entregas/` com peso `150` e frete `-1` | **400** com as mensagens de `peso_kg` e `valor_frete` |
| `POST /api/entregas/1/atualizar_status/` com `{"status": "entregue"}` | **400**, não pode pular etapa |
| `POST /api/entregas/9/atualizar_status/` com `{"status": "devolvido"}` | **409**, entrega já finalizada |
| `DELETE /api/clientes/1/` | **409**, cliente tem entregas |

Corpo do POST com erro 400:

```json
{
  "codigo_rastreio": "TR20269999BR",
  "destinatario": "Teste",
  "cidade_destino": "Teresina",
  "peso_kg": "150",
  "valor_frete": "-1",
  "previsao_entrega": "2027-01-10",
  "rota": 1
}
```

Mostrar também o `/admin/` com as entidades cadastradas.

### 3. Clecio: documentação e banco

- Mostra o README: passo a passo, problemas comuns e o diagrama ER renderizado no GitHub.
- Explica as cardinalidades: rota obrigatória (`||--o{`) e cliente, motorista e veículo opcionais (`|o--o{`).
- Explica cada `on_delete` (resumo no final deste arquivo).
- Mostra a fixture e o `loaddata`.
- Mostra o backup com `mysqldump` e a restauração em um banco separado.
- Mostra o DBeaver: tabelas, dados da entrega e o diagrama gerado.

Demonstração:

```bash
python manage.py loaddata dados_iniciais
docker compose exec db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -u root --single-transaction --no-tablespaces "$MYSQL_DATABASE" > /tmp/backup.sql'
docker cp mysql_db:/tmp/backup.sql ../backup_transportadora.sql
```

No DBeaver: abrir `transportadora_entrega` e depois o **View Diagram**.

Para mostrar o `SET_NULL` funcionando (opcional, mexe nos dados):

1. `GET /api/entregas/?veiculo=4`: mostra a entrega `TR20260007BR` com veículo 4.
2. `DELETE /api/veiculos/4/`: 204.
3. `GET /api/entregas/7/`: a entrega continua existindo, com `"veiculo": null`.

Depois, restaurar o backup limpo.

### 4. Ludmilla: testes e qualidade

- Mostra a coleção Postman e a tabela de endpoints com os JSON de exemplo.
- Roda os testes automatizados:

```bash
python manage.py test transportadora -v 2
```

- Conta como foi o teste em clone limpo (clonar, seguir o README do zero e ver funcionar).
- Fecha a apresentação.

## Plano B

| Se acontecer | O que fazer |
| --- | --- |
| Docker não sobe ou porta 3306 ocupada | `sudo systemctl stop mysql` (Ubuntu) ou `mysqld` (Fedora) e `docker compose up -d db` de novo. Se não der, mostrar os prints do DBeaver e os JSON do README. |
| `migrate` falha porque o banco ainda está iniciando | Esperar o `(healthy)` e rodar de novo. Enquanto isso, quem está falando continua pela explicação do código. |
| Dados bagunçados durante a demonstração | Restaurar o backup limpo no banco principal (seção de backup do README). |
| `runserver` com a porta 8000 ocupada | `python manage.py runserver 8001` e trocar a porta no Postman. |
| Internet cai (GitHub fora) | Abrir o README local no VS Code com preview de Markdown e mostrar o diagrama pelo DBeaver. |
| Notebook de quem apresenta falha | Outro integrante com o projeto já rodando assume. Combinar antes quem é o notebook reserva. |
| Postman não abre | Usar a interface navegável do DRF em `http://127.0.0.1:8000/api/`. |

## Perguntas prováveis do professor

**Por que MySQL em Docker e não instalado na máquina?**
Todo mundo do grupo roda a mesma versão (8.0) com a mesma configuração, sem instalar nada além do Docker.

**Por que o `.env` não vai para o Git?**
Ele tem senhas. O repositório tem só o `.env.example`, com os nomes das variáveis e valores de exemplo.

**Qual a diferença entre `PROTECT`, `SET_NULL` e `CASCADE`?**
`PROTECT` impede apagar o registro se houver entregas ligadas. `SET_NULL` apaga e deixa a FK das entregas como nula. `CASCADE` apaga junto os registros ligados.

**Por que cliente é `PROTECT` e motorista é `SET_NULL`?**
O cliente é a quem o serviço foi prestado e cobrado, então não pode sumir enquanto houver entregas. Já o motorista pode sair da empresa sem que as entregas deixem de existir.

**Por que a rota é obrigatória e as outras FKs não?**
Toda entrega precisa de um trajeto. O cliente, o motorista e o veículo podem ser definidos depois.

**Por que o histórico usa `CASCADE`?**
O histórico só tem sentido junto com a entrega. Apagou a entrega, o histórico dela vai junto.

**Para que serve o `related_name`?**
É o nome usado para acessar o caminho inverso, por exemplo `cliente.entregas.all()` ou `entrega.historico_status.all()`.

**Por que 409 e não 400?**
O 400 é para dados inválidos na requisição. O 409 é quando a requisição está certa, mas conflita com o estado atual do recurso (a entrega já finalizada ou o cliente com entregas).

**O que é a fixture e por que usar?**
É um arquivo JSON com dados de exemplo carregado com `loaddata`. Qualquer pessoa do grupo ou o professor tem os mesmos dados para testar, sem cadastrar tudo à mão.

**A fixture passa pelas validações da API?**
Não. O `loaddata` grava direto no banco. Por isso os dados foram montados respeitando as regras.

**Como vocês fazem backup?**
Com o `mysqldump` rodando dentro do container. O arquivo é copiado para fora com `docker cp` e restaurado em um banco separado para conferir.

**Onde está o `annotate`?**
No `/api/entregas/resumo/`: `values('status').annotate(total=Count('id'))` conta as entregas por status.

**O que acontece se apagar o volume do Docker?**
Todos os dados do banco são perdidos. Por isso existe o backup.

## Resumo dos `on_delete` (para a fala do Clecio)

- `Entrega.cliente` → `PROTECT`: não deixa apagar o cliente que tem entregas (a API responde 409).
- `Entrega.motorista` → `SET_NULL`: apagou o motorista, a entrega fica sem motorista.
- `Entrega.rota` → `PROTECT`: não deixa apagar a rota usada por entregas (a API responde 409).
- `Entrega.veiculo` → `SET_NULL`: apagou o veículo, a entrega fica sem veículo.
- `HistoricoStatus.entrega` → `CASCADE`: apagou a entrega, o histórico dela vai junto.
