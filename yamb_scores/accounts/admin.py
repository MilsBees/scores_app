from django.contrib import admin
from django.contrib.admin.utils import unquote
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import AccountStatus
from .passwords import require_password_change

User = get_user_model()


class AccountStatusInline(admin.StackedInline):
    model = AccountStatus
    can_delete = False
    max_num = 1


class ScoresUserAdmin(UserAdmin):
    """Django's user admin, plus: people must choose their own password after you set one."""

    def get_inlines(self, request, obj):
        return [AccountStatusInline] if obj else []

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and not obj.is_superuser:
            require_password_change(obj)

    def user_change_password(self, request, id, form_url=''):
        response = super().user_change_password(request, id, form_url)
        changed = request.method == 'POST' and response.status_code == 302
        if changed and str(request.user.pk) != unquote(id):
            require_password_change(User.objects.get(pk=unquote(id)))
        return response


admin.site.unregister(User)
admin.site.register(User, ScoresUserAdmin)
