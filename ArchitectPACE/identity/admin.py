from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, Role


@admin.register(User)
class UserAdmin(BaseUserAdmin):

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'is_active',
    )

    list_filter = (
        'is_active',
        'is_staff',
        'is_superuser',
    )

    search_fields = (
        'username',
        'email',
        'first_name',
        'last_name',
    )

    ordering = ('username',)

    filter_horizontal = (
        'groups',
        'user_permissions',
        'roles',
    )

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            'ArchitectPACE Information',
            {
                'fields': (
                    'phone',
                    'profile_photo',
                    'roles',
                )
            }
        ),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            'ArchitectPACE Information',
            {
                'fields': (
                    'email',
                    'phone',
                    'profile_photo',
                    'roles',
                )
            }
        ),
    )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'description',
    )

    search_fields = (
        'name',
    )