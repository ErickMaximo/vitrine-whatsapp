from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("<slug:slug>/", views.loja_detail, name="loja_detail"),
    path("<slug:slug>/pedido/", views.criar_pedido, name="criar_pedido"),
    path("<slug:slug>/pedido/<str:codigo>/pix-qr.svg", views.pix_qr, name="pix_qr"),
]
