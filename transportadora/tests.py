from datetime import timedelta
from decimal import Decimal

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Cliente, Entrega, Motorista, Rota, Veiculo
from .regras import esta_finalizada, transicao_valida


def criar_rota(**kwargs):
    dados = {
        'nome': 'Rota São Luís - Teresina',
        'cidade_origem': 'São Luís',
        'cidade_destino': 'Teresina',
        'distancia_km': Decimal('450.0'),
    }
    dados.update(kwargs)
    return Rota.objects.create(**dados)


def criar_entrega(**kwargs):
    """Cria uma entrega com valores padrão, que podem ser sobrescritos."""
    dados = {
        'codigo_rastreio': 'TR20260001BR',
        'destinatario': 'Maria Silva',
        'cidade_destino': 'São Luís',
        'peso_kg': Decimal('2.50'),
        'valor_frete': Decimal('35.90'),
        'previsao_entrega': timezone.localdate() + timedelta(days=10),
    }
    if 'rota' not in kwargs:
        dados['rota'] = criar_rota()
    dados.update(kwargs)
    return Entrega.objects.create(**dados)


def payload_valido(rota_id=None, **kwargs):
    """Corpo JSON válido para criar uma entrega pela API."""
    dados = {
        'codigo_rastreio': 'TR20260099BR',
        'destinatario': 'João Souza',
        'cidade_destino': 'Teresina',
        'peso_kg': '4.20',
        'valor_frete': '42.00',
        'previsao_entrega': str(timezone.localdate() + timedelta(days=5)),
    }
    if rota_id is not None:
        dados['rota'] = rota_id
    dados.update(kwargs)
    return dados


# ---------------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------------
class EntregaModelTests(TestCase):
    def setUp(self):
        self.entrega = criar_entrega()

    def test_modelo_entrega_criado_corretamente(self):
        self.assertEqual(Entrega.objects.count(), 1)
        self.assertEqual(self.entrega.destinatario, 'Maria Silva')
        self.assertIsNotNone(self.entrega.criado_em)

    def test_status_padrao_e_previsao_entrega(self):
        self.assertEqual(self.entrega.status, 'postado')
        self.assertEqual(
            self.entrega.previsao_entrega,
            timezone.localdate() + timedelta(days=10),
        )

    def test_str(self):
        self.assertEqual(str(self.entrega), 'TR20260001BR - Maria Silva (postado)')

    def test_ordenacao_mais_recentes_primeiro(self):
        self.assertEqual(Entrega._meta.ordering, ['-criado_em'])


# ---------------------------------------------------------------------------
# Regras de transição de status (regras.py)
# ---------------------------------------------------------------------------
class RegrasStatusTests(SimpleTestCase):
    def test_transicoes_validas(self):
        self.assertTrue(transicao_valida('postado', 'em_transito'))
        self.assertTrue(transicao_valida('em_transito', 'entregue'))
        self.assertTrue(transicao_valida('em_transito', 'devolvido'))

    def test_transicoes_invalidas(self):
        self.assertFalse(transicao_valida('postado', 'entregue'))
        self.assertFalse(transicao_valida('postado', 'devolvido'))
        self.assertFalse(transicao_valida('em_transito', 'postado'))
        self.assertFalse(transicao_valida('entregue', 'em_transito'))
        self.assertFalse(transicao_valida('inexistente', 'postado'))

    def test_status_finalizados(self):
        self.assertTrue(esta_finalizada('entregue'))
        self.assertTrue(esta_finalizada('devolvido'))
        self.assertFalse(esta_finalizada('postado'))
        self.assertFalse(esta_finalizada('em_transito'))


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------
class EntregaCrudTests(APITestCase):
    def setUp(self):
        self.rota = criar_rota()
        self.entrega = criar_entrega()
        self.url_lista = reverse('entrega-list')
        self.url_detalhe = reverse('entrega-detail', args=[self.entrega.id])

    def test_listar_entregas(self):
        resposta = self.client.get(self.url_lista)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]['codigo_rastreio'], 'TR20260001BR')

    def test_criar_entrega(self):
        resposta = self.client.post(
            self.url_lista, payload_valido(rota_id=self.rota.id), format='json'
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Entrega.objects.count(), 2)
        self.assertEqual(resposta.data['status'], 'postado')
        self.assertIn('id', resposta.data)
        self.assertIn('criado_em', resposta.data)

    def test_detalhar_entrega(self):
        resposta = self.client.get(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['id'], self.entrega.id)

    def test_atualizar_entrega_put(self):
        dados = payload_valido(
            rota_id=self.rota.id,
            codigo_rastreio='TR20260001BR',
            destinatario='Maria S. Lima',
        )
        resposta = self.client.put(self.url_detalhe, dados, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.entrega.refresh_from_db()
        self.assertEqual(self.entrega.destinatario, 'Maria S. Lima')

    def test_atualizar_entrega_patch(self):
        resposta = self.client.patch(self.url_detalhe, {'cidade_destino': 'Imperatriz'}, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.entrega.refresh_from_db()
        self.assertEqual(self.entrega.cidade_destino, 'Imperatriz')

    def test_excluir_entrega(self):
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Entrega.objects.filter(id=self.entrega.id).exists())

    def test_detalhar_id_inexistente_retorna_404(self):
        resposta = self.client.get(reverse('entrega-detail', args=[9999]))
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_excluir_id_inexistente_retorna_404(self):
        resposta = self.client.delete(reverse('entrega-detail', args=[9999]))
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_codigo_rastreio_duplicado_retorna_400(self):
        resposta = self.client.post(
            self.url_lista,
            payload_valido(rota_id=self.rota.id, codigo_rastreio='TR20260001BR'),
            format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('codigo_rastreio', resposta.data)

    def test_campos_obrigatorios_retorna_400(self):
        resposta = self.client.post(self.url_lista, {}, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        for campo in ['codigo_rastreio', 'destinatario', 'cidade_destino',
                      'peso_kg', 'valor_frete', 'previsao_entrega', 'rota']:
            self.assertIn(campo, resposta.data)


# ---------------------------------------------------------------------------
# Validações do serializer
# ---------------------------------------------------------------------------
class EntregaValidacaoTests(APITestCase):
    def setUp(self):
        self.url_lista = reverse('entrega-list')
        self.rota = criar_rota()

    def postar(self, **kwargs):
        dados = payload_valido(rota_id=self.rota.id, **kwargs)
        return self.client.post(self.url_lista, dados, format='json')

    def test_peso_zero_retorna_400(self):
        resposta = self.postar(peso_kg='0')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('peso_kg', resposta.data)

    def test_peso_negativo_retorna_400(self):
        resposta = self.postar(peso_kg='-1.00')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('peso_kg', resposta.data)

    def test_peso_acima_de_100_retorna_400(self):
        resposta = self.postar(peso_kg='100.01')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('peso_kg', resposta.data)

    def test_peso_no_limite_de_100_e_aceito(self):
        resposta = self.postar(peso_kg='100.00')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_frete_negativo_retorna_400(self):
        resposta = self.postar(valor_frete='-0.01')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('valor_frete', resposta.data)

    def test_frete_zero_e_aceito(self):
        resposta = self.postar(valor_frete='0.00')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_codigo_rastreio_curto_retorna_400(self):
        resposta = self.postar(codigo_rastreio='AB1')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('codigo_rastreio', resposta.data)

    def test_codigo_rastreio_normalizado(self):
        resposta = self.postar(codigo_rastreio='  tr2026abc  ')
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['codigo_rastreio'], 'TR2026ABC')

    def test_status_inexistente_na_criacao_retorna_400(self):
        resposta = self.postar(status='perdido')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('status', resposta.data)


# ---------------------------------------------------------------------------
# Filtros da listagem
# ---------------------------------------------------------------------------
class EntregaFiltroTests(APITestCase):
    def setUp(self):
        self.url_lista = reverse('entrega-list')
        criar_entrega(codigo_rastreio='AAAA0001', cidade_destino='São Luís', status='postado')
        criar_entrega(codigo_rastreio='AAAA0002', cidade_destino='Teresina', status='em_transito')
        criar_entrega(codigo_rastreio='AAAA0003', cidade_destino='São Paulo', status='em_transito')

    def codigos(self, resposta):
        return sorted(item['codigo_rastreio'] for item in resposta.data)

    def test_filtro_por_status(self):
        resposta = self.client.get(self.url_lista, {'status': 'em_transito'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(self.codigos(resposta), ['AAAA0002', 'AAAA0003'])

    def test_filtro_por_cidade_parcial_sem_diferenciar_maiusculas(self):
        resposta = self.client.get(self.url_lista, {'cidade_destino': 'são'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(self.codigos(resposta), ['AAAA0001', 'AAAA0003'])

    def test_filtros_combinados(self):
        resposta = self.client.get(
            self.url_lista, {'status': 'em_transito', 'cidade_destino': 'Paulo'}
        )
        self.assertEqual(self.codigos(resposta), ['AAAA0003'])

    def test_filtro_sem_resultado(self):
        resposta = self.client.get(self.url_lista, {'status': 'devolvido'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data, [])

    def test_filtros_por_relacionamentos(self):
        cliente = Cliente.objects.create(
            nome='Cliente teste', cpf_cnpj='12345678901', email='cliente@example.com',
            telefone='98999999999', cidade='Teresina',
        )
        motorista = Motorista.objects.create(
            nome='Motorista teste', cnh='12345678901', categoria_cnh='B',
        )
        veiculo = Veiculo.objects.create(
            placa='ABC1234', modelo='Modelo', marca='Marca', ano=2025,
            capacidade_kg=Decimal('100.00'),
        )
        rota = criar_rota(nome='Rota filtrada')
        entrega = criar_entrega(
            codigo_rastreio='REL00001', cliente=cliente, motorista=motorista,
            veiculo=veiculo, rota=rota,
        )

        for relacionamento, objeto in (
            ('cliente', cliente), ('motorista', motorista),
            ('veiculo', veiculo), ('rota', rota),
        ):
            with self.subTest(relacionamento=relacionamento):
                resposta = self.client.get(self.url_lista, {relacionamento: objeto.pk})
                self.assertEqual(resposta.status_code, status.HTTP_200_OK)
                self.assertEqual(self.codigos(resposta), [entrega.codigo_rastreio])

    def test_filtro_por_relacionamento_com_id_invalido_retorna_lista_vazia(self):
        resposta = self.client.get(self.url_lista, {'motorista': 'invalido'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data, [])


class ClienteSerializerTests(APITestCase):
    def test_cpf_cnpj_aceita_somente_11_ou_14_digitos(self):
        for valor in ('12345678901', '12345678000199'):
            with self.subTest(valor=valor):
                resposta = self.client.post(reverse('cliente-list'), {
                    'nome': 'Cliente teste',
                    'cpf_cnpj': valor,
                    'email': f'{valor}@example.com',
                    'telefone': '98999999999',
                    'cidade': 'Teresina',
                }, format='json')
                self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_cpf_cnpj_com_tamanho_ou_caracteres_invalidos_retorna_400(self):
        for valor in (
            '1234567890', '123456789012', '123.456.789-01',
            '1234567800019a', '１２３４５６７８９０１',
        ):
            with self.subTest(valor=valor):
                resposta = self.client.post(reverse('cliente-list'), {
                    'nome': 'Cliente teste',
                    'cpf_cnpj': valor,
                    'email': f'teste{len(valor)}{valor[-1]}@example.com',
                    'telefone': '98999999999',
                    'cidade': 'Teresina',
                }, format='json')
                self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn('cpf_cnpj', resposta.data)


# ---------------------------------------------------------------------------
# Ação atualizar_status
# ---------------------------------------------------------------------------
class AtualizarStatusTests(APITestCase):
    def setUp(self):
        self.entrega = criar_entrega()

    def atualizar(self, novo_status=None, entrega=None):
        entrega = entrega or self.entrega
        url = reverse('entrega-atualizar-status', args=[entrega.id])
        dados = {} if novo_status is None else {'status': novo_status}
        return self.client.post(url, dados, format='json')

    def test_postado_para_em_transito(self):
        resposta = self.atualizar('em_transito')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['status'], 'em_transito')
        self.entrega.refresh_from_db()
        self.assertEqual(self.entrega.status, 'em_transito')

    def test_em_transito_para_entregue(self):
        self.atualizar('em_transito')
        resposta = self.atualizar('entregue')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['status'], 'entregue')

    def test_em_transito_para_devolvido(self):
        self.atualizar('em_transito')
        resposta = self.atualizar('devolvido')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['status'], 'devolvido')

    def test_pular_etapa_retorna_400(self):
        resposta = self.atualizar('entregue')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data['status_atual'], 'postado')
        self.assertEqual(resposta.data['transicoes_permitidas'], ['em_transito'])
        self.entrega.refresh_from_db()
        self.assertEqual(self.entrega.status, 'postado')

    def test_status_ausente_retorna_400(self):
        resposta = self.atualizar()
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('status_validos', resposta.data)

    def test_status_inexistente_retorna_400(self):
        resposta = self.atualizar('perdido')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('status_validos', resposta.data)

    def test_entrega_entregue_nao_pode_mudar_409(self):
        entrega = criar_entrega(codigo_rastreio='FIM00001', status='entregue')
        resposta = self.atualizar('devolvido', entrega=entrega)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resposta.data['status_atual'], 'entregue')

    def test_entrega_devolvida_nao_pode_mudar_409(self):
        entrega = criar_entrega(codigo_rastreio='FIM00002', status='devolvido')
        resposta = self.atualizar('em_transito', entrega=entrega)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_id_inexistente_retorna_404(self):
        url = reverse('entrega-atualizar-status', args=[9999])
        resposta = self.client.post(url, {'status': 'em_transito'}, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


# ---------------------------------------------------------------------------
# Ação resumo
# ---------------------------------------------------------------------------
class ResumoTests(APITestCase):
    def setUp(self):
        self.url = reverse('entrega-resumo')
        self.hoje = timezone.localdate()

    def test_resumo_sem_entregas(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['total'], 0)
        self.assertEqual(resposta.data['soma_valor_frete'], 0)
        self.assertEqual(resposta.data['media_peso_kg'], 0)
        self.assertEqual(resposta.data['atrasadas'], 0)
        self.assertEqual(
            resposta.data['por_status'],
            {'postado': 0, 'em_transito': 0, 'entregue': 0, 'devolvido': 0},
        )

    def test_resumo_com_entregas(self):
        ontem = self.hoje - timedelta(days=1)
        amanha = self.hoje + timedelta(days=1)
        # Atrasada: previsão passou e não foi finalizada.
        criar_entrega(codigo_rastreio='RES00001', status='postado', previsao_entrega=ontem,
                      peso_kg=Decimal('1.00'), valor_frete=Decimal('10.00'))
        # Atrasada.
        criar_entrega(codigo_rastreio='RES00002', status='em_transito', previsao_entrega=ontem,
                      peso_kg=Decimal('2.00'), valor_frete=Decimal('20.00'))
        # Não conta como atrasada: já foi entregue.
        criar_entrega(codigo_rastreio='RES00003', status='entregue', previsao_entrega=ontem,
                      peso_kg=Decimal('3.00'), valor_frete=Decimal('30.00'))
        # Não conta como atrasada: previsão ainda não chegou.
        criar_entrega(codigo_rastreio='RES00004', status='em_transito', previsao_entrega=amanha,
                      peso_kg=Decimal('6.00'), valor_frete=Decimal('15.50'))

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['total'], 4)
        self.assertEqual(
            resposta.data['por_status'],
            {'postado': 1, 'em_transito': 2, 'entregue': 1, 'devolvido': 0},
        )
        self.assertEqual(resposta.data['soma_valor_frete'], 75.50)
        self.assertEqual(resposta.data['media_peso_kg'], 3.00)
        self.assertEqual(resposta.data['atrasadas'], 2)
        self.assertEqual(resposta.data['data_referencia'], self.hoje)

    def test_resumo_respeita_filtros(self):
        criar_entrega(codigo_rastreio='RES00010', cidade_destino='Teresina')
        criar_entrega(codigo_rastreio='RES00011', cidade_destino='São Luís')
        resposta = self.client.get(self.url, {'cidade_destino': 'teresina'})
        self.assertEqual(resposta.data['total'], 1)
    # TODO: Preencher os testes de rota assim que views/urls estiverem prontas:
    # - GET listagem -> 200
    # - POST criação -> 201
    # - GET filtros (status, cidade_destino) -> 200
    # - POST atualizar_status válido -> 200
    # - POST atualizar_status inválido (ex: já entregue/devolvido) -> 409
    # - GET/DELETE ID inexistente -> 404
    # - DELETE entrega -> 204
