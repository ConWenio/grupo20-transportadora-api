from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ClienteViewSet,
    EntregaResumoView,
    EntregaViewSet,
    HistoricoStatusViewSet,
    MotoristaViewSet,
    RotaViewSet,
    VeiculoViewSet,
)

router = DefaultRouter()
router.register(r'entregas', EntregaViewSet, basename='entrega')
router.register(r'clientes', ClienteViewSet, basename='cliente')
router.register(r'motoristas', MotoristaViewSet, basename='motorista')
router.register(r'rotas', RotaViewSet, basename='rota')
router.register(r'veiculos', VeiculoViewSet, basename='veiculo')
router.register(r'historico-status', HistoricoStatusViewSet, basename='historico-status')

urlpatterns = [
    # Precisa vir antes do router: senão "resumo" seria tratado como o id
    # de uma entrega pela rota /api/entregas/<id>/.
    path('entregas/resumo/', EntregaResumoView.as_view(), name='entrega-resumo'),
    path('', include(router.urls)),
]