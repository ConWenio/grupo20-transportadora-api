from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status as http_status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cliente, Entrega, HistoricoStatus, Motorista, Rota, Veiculo
from .regras import STATUS_FINALIZADOS, TRANSICOES_PERMITIDAS, esta_finalizada, transicao_valida
from .serializers import (
    ClienteSerializer,
    EntregaSerializer,
    HistoricoStatusSerializer,
    MotoristaSerializer,
    RotaSerializer,
    VeiculoSerializer,
)


def filtrar_entregas(query_params):
    # Aplica filtros de status, cidade de destino e relacionamentos (FKs).
    queryset = Entrega.objects.all()
    status = query_params.get('status')
    cidade_destino = query_params.get('cidade_destino')

    if status:
        queryset = queryset.filter(status=status)
    if cidade_destino:
        queryset = queryset.filter(cidade_destino__icontains=cidade_destino)

    # Filtra pelos IDs das relações diretas da Entrega. Valores inválidos
    # retornam uma lista vazia, em vez de provocar erro no banco.
    for relacionamento in ('cliente', 'motorista', 'rota', 'veiculo'):
        valor_id = query_params.get(relacionamento)
        if valor_id:
            if not valor_id.isascii() or not valor_id.isdigit():
                return queryset.none()
            queryset = queryset.filter(**{f'{relacionamento}_id': valor_id})

    return queryset


class ClienteViewSet(viewsets.ModelViewSet):
    serializer_class = ClienteSerializer

    def get_queryset(self):
        queryset = Cliente.objects.all()
        cidade = self.request.query_params.get('cidade')
        if cidade:
            queryset = queryset.filter(cidade__icontains=cidade)
        return queryset

    def destroy(self, request, *args, **kwargs):
        cliente = self.get_object()
        try:
            self.perform_destroy(cliente)
        except ProtectedError:
            return Response(
                {
                    'detail': 'Não é possível excluir este cliente porque existem entregas vinculadas a ele.'
                },
                status=http_status.HTTP_409_CONFLICT,
            )
        return Response(status=http_status.HTTP_204_NO_CONTENT)


class MotoristaViewSet(viewsets.ModelViewSet):
    serializer_class = MotoristaSerializer

    def get_queryset(self):
        queryset = Motorista.objects.all()
        ativo = self.request.query_params.get('ativo')
        categoria_cnh = self.request.query_params.get('categoria_cnh')

        if ativo is not None:
            if ativo.lower() in ('true', '1'):
                queryset = queryset.filter(ativo=True)
            elif ativo.lower() in ('false', '0'):
                queryset = queryset.filter(ativo=False)
        if categoria_cnh:
            queryset = queryset.filter(categoria_cnh=categoria_cnh.upper())

        return queryset


class RotaViewSet(viewsets.ModelViewSet):
    serializer_class = RotaSerializer

    def get_queryset(self):
        queryset = Rota.objects.all()
        cidade_origem = self.request.query_params.get('cidade_origem')
        cidade_destino = self.request.query_params.get('cidade_destino')

        if cidade_origem:
            queryset = queryset.filter(cidade_origem__icontains=cidade_origem)
        if cidade_destino:
            queryset = queryset.filter(cidade_destino__icontains=cidade_destino)

        return queryset

    def destroy(self, request, *args, **kwargs):
        rota = self.get_object()
        try:
            self.perform_destroy(rota)
        except ProtectedError:
            return Response(
                {
                    'detail': 'Não é possível excluir esta rota porque existem entregas vinculadas a ela.'
                },
                status=http_status.HTTP_409_CONFLICT,
            )
        return Response(status=http_status.HTTP_204_NO_CONTENT)


class VeiculoViewSet(viewsets.ModelViewSet):
    serializer_class = VeiculoSerializer

    def get_queryset(self):
        queryset = Veiculo.objects.all()
        placa = self.request.query_params.get('placa')
        marca = self.request.query_params.get('marca')

        if placa:
            queryset = queryset.filter(placa__icontains=placa)
        if marca:
            queryset = queryset.filter(marca__icontains=marca)

        return queryset


class HistoricoStatusViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = HistoricoStatusSerializer

    def get_queryset(self):
        queryset = HistoricoStatus.objects.select_related('entrega').all()
        entrega_id = self.request.query_params.get('entrega')
        if entrega_id:
            queryset = queryset.filter(entrega_id=entrega_id)
        return queryset


class EntregaViewSet(viewsets.ModelViewSet):
    serializer_class = EntregaSerializer

    def get_queryset(self):
        return filtrar_entregas(self.request.query_params)

    # POST /api/entregas/{id}/atualizar_status/
    @action(detail=True, methods=['post'])
    def atualizar_status(self, request, pk=None):
        # muda o status de uma entrega respeitando o fluxo definido em regras.py.

        entrega = self.get_object()
        novo_status = request.data.get('status')
        status_validos = [valor for valor, _rotulo in Entrega.STATUS_CHOICES]

        if not novo_status:
            return Response(
                {'detail': 'Informe o novo status no campo "status".',
                 'status_validos': status_validos},
                status=http_status.HTTP_400_BAD_REQUEST,
            )
        if novo_status not in status_validos:
            return Response(
                {'detail': f'Status "{novo_status}" não existe.',
                 'status_validos': status_validos},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        observacao = request.data.get('observacao', '')
        if not isinstance(observacao, str) or len(observacao) > 200:
            return Response(
                {'observacao': ['A observação deve ser um texto de até 200 caracteres.']},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        if esta_finalizada(entrega.status):
            return Response(
                {'detail': f'A entrega já está finalizada com status "{entrega.status}" '
                           'e não pode mais ter o status alterado.',
                 'status_atual': entrega.status},
                status=http_status.HTTP_409_CONFLICT,
            )

        if not transicao_valida(entrega.status, novo_status):
            permitidas = TRANSICOES_PERMITIDAS[entrega.status]
            return Response(
                {'detail': f'Transição inválida: "{entrega.status}" -> "{novo_status}". '
                           f'A partir de "{entrega.status}" só é permitido ir para: '
                           f'{", ".join(permitidas)}.',
                 'status_atual': entrega.status,
                 'transicoes_permitidas': permitidas},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        status_anterior = entrega.status
        with transaction.atomic():
            entrega.status = novo_status
            entrega.save(update_fields=['status'])
            HistoricoStatus.objects.create(
                entrega=entrega,
                status_anterior=status_anterior,
                status_novo=novo_status,
                observacao=observacao,
            )
        return Response(self.get_serializer(entrega).data, status=http_status.HTTP_200_OK)


class EntregaResumoView(APIView):
    # GET /api/entregas/resumo/
    # Rota auxiliar escrita com APIView (a principal usa ModelViewSet + DefaultRouter).
    # Só define get(): outros verbos (POST, PUT, DELETE...) recebem 405 automaticamente.

    def get(self, request):
        queryset = filtrar_entregas(request.query_params)
        hoje = timezone.localdate()

        contagens_annotate = (
            queryset.values('status')
            .annotate(total=Count('id'))
        )
        mapa_status = {item['status']: item['total'] for item in contagens_annotate}
        por_status = {
            valor: mapa_status.get(valor, 0) for valor, _rotulo in Entrega.STATUS_CHOICES
        }

        dados = queryset.aggregate(
            total=Count('id'),
            soma_valor_frete=Sum('valor_frete'),
            media_peso_kg=Avg('peso_kg'),
            atrasadas=Count(
                'id',
                filter=Q(previsao_entrega__lt=hoje) & ~Q(status__in=STATUS_FINALIZADOS),
            ),
        )

        soma_frete = dados['soma_valor_frete']
        media_peso = dados['media_peso_kg']

        return Response({
            'total': dados['total'],
            'por_status': por_status,
            'soma_valor_frete': round(float(soma_frete), 2) if soma_frete is not None else 0,
            'media_peso_kg': round(float(media_peso), 2) if media_peso is not None else 0,
            'atrasadas': dados['atrasadas'],
            'data_referencia': hoje,
        })
