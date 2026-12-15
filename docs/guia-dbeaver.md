# Guia do DBeaver

Como instalar o DBeaver, conectar no MySQL do projeto e tirar os prints da documentação.

Antes de começar, o banco precisa estar rodando e com dados:

```bash
docker compose up -d db
docker compose ps            # esperar (healthy)
python manage.py migrate
python manage.py loaddata dados_iniciais
```

## 1. Instalação

Use a versão gratuita, **DBeaver Community**.

### Fedora

Opção 1, pelo Flatpak (Flathub):

```bash
flatpak install flathub io.dbeaver.DBeaverCommunity
flatpak run io.dbeaver.DBeaverCommunity
```

Opção 2, pelo pacote RPM do site oficial (https://dbeaver.io/download/):

```bash
wget https://dbeaver.io/files/dbeaver-ce-latest-stable.x86_64.rpm
sudo dnf install ./dbeaver-ce-latest-stable.x86_64.rpm
```

O pacote RPM já vem com o Java embutido.

### Windows

Opção 1: baixe o instalador "Windows (installer)" em https://dbeaver.io/download/ e siga o assistente.

Opção 2, pelo winget no PowerShell:

```powershell
winget search dbeaver
winget install dbeaver.dbeaver
```

Se o ID mostrado pelo `winget search` for diferente, use o que aparecer na busca.

## 2. Criar a conexão

1. Clique em **Database > New Database Connection** (ou no ícone de tomada com "+").
2. Escolha **MySQL** e clique em **Next**.
3. Na primeira vez, o DBeaver pede para baixar o driver do MySQL. Aceite.
4. Preencha a aba **Main** com os valores do seu `.env`:

| Campo no DBeaver | Valor | Vem de |
| --- | --- | --- |
| Server Host | `127.0.0.1` | `DB_HOST` |
| Port | `3306` | `DB_PORT` (é a porta publicada no `docker-compose.yml`) |
| Database | o nome que está no `.env` | `DB_NAME` |
| Username | o usuário que está no `.env` | `DB_USER` |
| Password | a senha que está no `.env` | `DB_PASSWORD` |

Não use o `root` para o dia a dia. O `DB_USER` é o mesmo usuário que o Django usa.

5. Antes de testar, faça o ajuste da seção 3 abaixo.
6. Clique em **Test Connection**. Deve aparecer **Connected**.
7. Clique em **Finish**.

## 3. Erro "Public Key Retrieval is not allowed"

Esse erro aparece no **Test Connection** com o MySQL 8.0.

**Por que acontece:** o MySQL 8.0 usa por padrão o método de login `caching_sha2_password`. Quando a conexão é feita sem SSL, o driver precisa pedir a chave pública do servidor para enviar a senha criptografada. Por segurança, o driver JDBC do MySQL vem com esse pedido bloqueado.

**Como resolver:**

1. Na tela da conexão, abra a aba **Driver properties**.
2. Procure a propriedade `allowPublicKeyRetrieval` e mude para `true`.
3. Se o erro continuar, mude também `useSSL` para `false`.
4. Clique em **Test Connection** de novo.

Se a conexão já foi criada, clique com o botão direito nela > **Edit Connection** (F4) > **Driver properties**.

Isso só deve ser usado em ambiente local, como aqui, onde o banco está na própria máquina.

## 4. Abrir as tabelas

1. No painel **Database Navigator**, expanda: conexão > **Databases** > nome do `DB_NAME` > **Tables**.
2. As tabelas do projeto começam com `transportadora_`:
   - `transportadora_cliente`
   - `transportadora_motorista`
   - `transportadora_rota`
   - `transportadora_veiculo`
   - `transportadora_entrega`
   - `transportadora_historicostatus`
3. As tabelas `auth_*` e `django_*` são do próprio Django (usuários, sessões, migrations).
4. Clique duas vezes em uma tabela e abra a aba **Data** para ver os registros. A aba **Properties** mostra as colunas, e a aba **Foreign Keys** mostra as FKs.

Para mostrar as FKs funcionando, dá para abrir um editor SQL (**SQL Editor > New SQL script**, ou Ctrl+]) e rodar:

```sql
SELECT e.codigo_rastreio, e.status, c.nome AS cliente, m.nome AS motorista,
       r.nome AS rota, v.placa
FROM transportadora_entrega e
LEFT JOIN transportadora_cliente c ON c.id = e.cliente_id
LEFT JOIN transportadora_motorista m ON m.id = e.motorista_id
JOIN transportadora_rota r ON r.id = e.rota_id
LEFT JOIN transportadora_veiculo v ON v.id = e.veiculo_id
ORDER BY e.codigo_rastreio;
```

Os `LEFT JOIN` são porque cliente, motorista e veículo podem ser nulos. A rota usa `JOIN` normal porque é obrigatória.

## 5. Ver o diagrama (View Diagram)

1. No **Database Navigator**, clique com o botão direito no banco (`DB_NAME`) ou na pasta **Tables**.
2. Escolha **View Diagram**.
3. O DBeaver desenha todas as tabelas, incluindo as do Django. As linhas entre as tabelas são as FKs.

Para um diagrama só com as tabelas do projeto:

1. Selecione as 6 tabelas `transportadora_*` (Ctrl + clique).
2. Clique com o botão direito > **View Diagram**. Se essa opção não aparecer com várias tabelas selecionadas, use **File > New > DBeaver > ER Diagram**, dê um nome e marque só as tabelas `transportadora_*`.
3. Use **Layout > Arrange** (ou o botão de organizar) para arrumar as caixas antes do print.

## 6. Prints

Salve os arquivos em `docs/img/` com exatamente estes nomes. No `README.md` os links já estão prontos dentro de um comentário HTML: depois de adicionar as imagens, é só descomentar.

| Arquivo | O que mostrar |
| --- | --- |
| `docs/img/dbeaver-01-conexao.png` | Aba **Main** da conexão preenchida (a senha aparece como pontos) |
| `docs/img/dbeaver-02-driver-properties.png` | Aba **Driver properties** com `allowPublicKeyRetrieval = true` |
| `docs/img/dbeaver-03-teste-conexao.png` | Janela do **Test Connection** com "Connected" |
| `docs/img/dbeaver-04-tabelas.png` | **Database Navigator** com as tabelas `transportadora_*` aparecendo |
| `docs/img/dbeaver-05-dados-entrega.png` | Aba **Data** da tabela `transportadora_entrega` com os dados da fixture |
| `docs/img/dbeaver-06-diagrama-er.png` | Diagrama das 6 tabelas `transportadora_*` com as FKs |
| `docs/img/dbeaver-07-restore.png` | Banco `transportadora_restore` com as tabelas, depois de restaurar o backup |

Cuidados com os prints:

- Não deixe senha visível (nem em texto, nem em terminal aberto atrás).
- Para o print 07, o `DB_USER` não tem acesso ao banco `transportadora_restore`. Crie outra conexão com o usuário `root` e a senha `DB_ROOT_PASSWORD`, ou rode a consulta de conferência do README pelo terminal.
- O print `docs/conexao_dbeaver.png` já existe no repositório e continua no README.
