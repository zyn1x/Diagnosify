from django.contrib import admin

from . import models as m
from .records import (
    Brand,
    Disease,
    Indication,
    MedicalSource,
    Medicine,
    ModelVersion,
    Pharmacy,
    Question,
    Report,
    SafetyPolicy,
    Symptom,
)
from .retrieval import ingest

for model in (m.Audit, m.Consent):

    @admin.register(model)
    class AuditAdmin(admin.ModelAdmin):
        def has_add_permission(self, request):
            return False

        def has_change_permission(self, request, obj=None):
            return False

        def has_delete_permission(self, request, obj=None):
            return False


admin.site.register([SafetyPolicy, Symptom])

admin.site.register(Question)

admin.site.register([Medicine, Disease, Brand, Pharmacy, Indication])


@admin.register(MedicalSource)
class SourceAdmin(admin.ModelAdmin):
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.passages.all().delete()
        if obj.approved:
            ingest(obj)


admin.site.register(ModelVersion, AuditAdmin)


@admin.register(Report)
class JobAdmin(AuditAdmin):
    list_display = ("id", "created", "status")
    fields = ("id", "created", "status")
    readonly_fields = fields
