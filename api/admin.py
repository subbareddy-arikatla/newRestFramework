# from django.contrib import admin

# # Register your models here.
# from api.models import Order,OrderItem

# class OrderItemInLine(admin.TabularInline):
#     model=OrderItem
# class OrderAdmin(admin.ModelAdmin):
#     inlines=[
#         OrderItemInLine
#     ]
# admin.site.register(Order,OrderAdmin)

from django.contrib import admin
from .models import User

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'username', 'role', 'approved', 'is_active')
    list_filter = ('role', 'approved', 'is_active')
    search_fields = ('email', 'username')
