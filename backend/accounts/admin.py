from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'last_name', 'first_name', 'middle_name', 'faculty', 'is_active')
    search_fields = ('username', 'last_name', 'first_name', 'middle_name', 'phone')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Профиль', {
            'fields': ('middle_name', 'phone', 'birth_date', 'faculty', 'course', 'study_group', 'photo',
                       'must_change_password'),
        }),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('ФИО', {'fields': ('last_name', 'first_name', 'middle_name')}),
    )
