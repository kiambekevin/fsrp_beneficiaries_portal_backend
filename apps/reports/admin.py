from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import ReportJob, ReportTemplate


@admin.register(ReportJob)
class ReportJobAdmin(ModelAdmin):
    list_display = ('job_id', 'report_type', 'file_format', 'status', 
                    'row_count', 'requested_by', 'created_at')
    list_filter = ('report_type', 'file_format', 'status')
    search_fields = ('job_id', 'requested_by')
    date_hierarchy = 'created_at'
    readonly_fields = ('job_id', 'created_at', 'started_at', 'completed_at', 
                       'file_path', 'file_size_bytes', 'download_token', 'expires_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(ReportTemplate)
class ReportTemplateAdmin(ModelAdmin):
    list_display = ('name', 'report_type', 'file_format', 'schedule_cron', 'is_active')
    list_filter = ('report_type', 'file_format', 'is_active')
    search_fields = ('name',)