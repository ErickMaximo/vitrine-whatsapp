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


from .models import BairroEntrega, ItemPedido, Pedido


@admin.register(BairroEntrega)
class BairroEntregaAdmin(admin.ModelAdmin):
    list_display = ("nome", "loja", "taxa", "ativo", "ordem")
    list_filter = ("loja", "ativo")


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0
    readonly_fields = ("produto", "nome", "preco_unitario", "quantidade")


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "loja", "cliente_nome", "tipo", "total", "status", "criado_em")
    list_filter = ("loja", "status", "tipo", "pagamento")
    search_fields = ("codigo", "cliente_nome", "cliente_telefone")
    inlines = [ItemPedidoInline]
    readonly_fields = ("codigo", "subtotal", "taxa_entrega", "total", "criado_em")
