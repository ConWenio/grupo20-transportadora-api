from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EntregaResumoView, EntregaViewSet

router = DefaultRouter()
router.register(r'entregas', EntregaViewSet, basename='entrega')

urlpatterns = [
    # Precisa vir antes do router: senão "resumo" seria tratado como o id
    # de uma entrega pela rota /api/entregas/<id>/.
    path('entregas/resumo/', EntregaResumoView.as_view(), name='entrega-resumo'),
    path('', include(router.urls)),
]
