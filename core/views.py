from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render

from .models import Categoria, Loja, Produto


def home(request):
    return render(request, "core/home.html")


def loja_detail(request, slug):
    loja = get_object_or_404(Loja, slug=slug, ativa=True)
    categorias = (
        Categoria.objects.filter(loja=loja, ativa=True)
        .prefetch_related(
            Prefetch(
                "produtos",
                queryset=Produto.objects.filter(loja=loja).order_by("ordem", "nome"),
            )
        )
        .order_by("ordem", "nome")
    )
    return render(
        request,
        "core/loja.html",
        {"loja": loja, "categorias": categorias, "status": loja.status()},
    )
