from datetime import date
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Entrega


class EntregaAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.entrega = Entrega.objects.create(
            codigo_rastreio="TR20260001BR",
            destinatario="Maria Silva",
            cidade_destino="São Luís",
            peso_kg=Decimal("2.50"),
            valor_frete=Decimal("35.90"),
            status="postado",
            previsao_entrega=date(2026, 12, 15),
        )

    def test_modelo_entrega_criado_corretamente(self):
        self.assertEqual(Entrega.objects.count(), 1)
        self.assertEqual(self.entrega.status, "postado")

<<<<<<< HEAD
<<<<<<< HEAD
=======
>>>>>>> 676f054 (test: adiciona validacao de status inicial e previsao de entrega)
    def test_status_padrao_e_previsao_entrega(self):
        self.assertEqual(self.entrega.status, "postado")
        self.assertEqual(self.entrega.previsao_entrega, date(2026, 12, 15))

<<<<<<< HEAD
=======
>>>>>>> 1ce92f2 (docs: adiciona exemplos JSON de requisicao e resposta no README)
=======
>>>>>>> 676f054 (test: adiciona validacao de status inicial e previsao de entrega)
    # TODO: Preencher os testes de rota assim que views/urls estiverem prontas:
    # - GET listagem -> 200
    # - POST criação -> 201
    # - GET filtros (status, cidade_destino) -> 200
    # - POST atualizar_status válido -> 200
    # - POST atualizar_status inválido (ex: já entregue/devolvido) -> 409
    # - GET/DELETE ID inexistente -> 404
    # - DELETE entrega -> 204
    
