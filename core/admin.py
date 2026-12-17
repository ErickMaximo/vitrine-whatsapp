from django.contrib import admin

from .models import Categoria, Horario, HorarioEspecial, Loja, Produto


@admin.register(Loja)
class LojaAdmin(admin.ModelAdmin):
    list_display = ("nome", "slug", "ativa")
    prepopulated_fields = {"slug": ("nome",)}


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nome", "loja", "ordem", "ativa")
    list_filter = ("loja", "ativa")


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ("nome", "loja", "categoria", "preco", "ativo", "destaque")
    list_filter = ("loja", "categoria", "ativo")
    search_fields = ("nome", "descricao")


@admin.register(Horario)
class HorarioAdmin(admin.ModelAdmin):
    list_display = ("loja", "dia_semana", "abre", "fecha")
    list_filter = ("loja",)


@admin.register(HorarioEspecial)
class HorarioEspecialAdmin(admin.ModelAdmin):
    list_display = ("loja", "data", "fechado", "abre", "fecha", "motivo")
    list_filter = ("loja",)
