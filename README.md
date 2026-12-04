# grupo20-transportadora-api

<<<<<<< HEAD
=======

>>>>>>> 1ce92f2 (docs: adiciona exemplos JSON de requisicao e resposta no README)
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
<<<<<<< HEAD

## Como rodar os testes

Com o ambiente virtual ativo, execute:

```bash
python manage.py test
```
=======
>>>>>>> 1ce92f2 (docs: adiciona exemplos JSON de requisicao e resposta no README)
