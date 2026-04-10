from django.contrib import admin
from .models import JournalEntry, EmotionalFact, EntityNode, EntityEdge, LinguisticProfile

@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'dominant_emotion', 'valence', 'cognitive_processing_score']
    list_filter = ['dominant_emotion', 'user']
    readonly_fields = ['valence', 'arousal', 'dominant_emotion', 'causal_word_count',
                       'insight_word_count', 'word_count', 'entities_json', 'ai_reflection']

@admin.register(EmotionalFact)
class EmotionalFactAdmin(admin.ModelAdmin):
    list_display = ['entry', 'dim_topic', 'dim_year', 'dim_month', 'measure_valence', 'measure_cognitive_score']

@admin.register(EntityNode)
class EntityNodeAdmin(admin.ModelAdmin):
    list_display = ['label', 'category', 'user', 'mention_count', 'average_valence']

@admin.register(EntityEdge)
class EntityEdgeAdmin(admin.ModelAdmin):
    list_display = ['source', 'target', 'weight', 'co_valence']

@admin.register(LinguisticProfile)
class LinguisticProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'healing_stage', 'avg_cognitive_score', 'total_entries_analyzed']
