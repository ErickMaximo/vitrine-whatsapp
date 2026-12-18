from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("painel/login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
    path("painel/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("painel/", views.painel, name="painel"),
    path("painel/pedido/<int:pedido_id>/status/", views.painel_pedido_status, name="painel_pedido_status"),
    path("painel/produto/", views.painel_produto, name="painel_produto"),
    path("painel/bairro/", views.painel_bairro, name="painel_bairro"),
    path("painel/pedido/<int:pedido_id>/excluir/", views.painel_pedido_excluir, name="painel_pedido_excluir"),
    path("painel/horarios/", views.painel_horarios, name="painel_horarios"),
    path("painel/produto/<int:produto_id>/excluir/", views.painel_produto_excluir, name="painel_produto_excluir"),
    path("<slug:slug>/", views.loja_detail, name="loja_detail"),
    path("<slug:slug>/pedido/", views.criar_pedido, name="criar_pedido"),
    path("<slug:slug>/pedido/<str:codigo>/pix-qr.svg", views.pix_qr, name="pix_qr"),
]
