from django.apps import AppConfig


class PsychiatristConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'psychiatrist'
    verbose_name = 'AI Psychiatrist (Mistral-backed pattern analysis)'
