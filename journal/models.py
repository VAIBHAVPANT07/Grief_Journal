"""
Models for Grief Journal

Three architectural layers:
1. JournalEntry — core transactional model
2. EmotionalFact — OLAP-style fact table for data warehouse queries
3. EntityNode / EntityEdge — graph data structure for entity relationship mapping
4. LinguisticProfile — NLP pipeline output (cognitive word tracking)
"""

from django.db import models
from django.contrib.auth.models import User
import json


# ─────────────────────────────────────────────────────────────
# CORE TRANSACTIONAL MODEL
# ─────────────────────────────────────────────────────────────

class JournalEntry(models.Model):
    """
    Primary journal entry. Stores raw text and processed NLP metadata.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='entries')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Sentiment dimensions (populated by NLP pipeline)
    valence = models.FloatField(null=True, blank=True)        # -1.0 to +1.0
    arousal = models.FloatField(null=True, blank=True)        # 0.0 to 1.0 (energy level)
    dominant_emotion = models.CharField(max_length=50, blank=True)

    # Linguistic shift markers (Pennebaker framework)
    causal_word_count = models.IntegerField(default=0)         # because, reason, cause...
    insight_word_count = models.IntegerField(default=0)        # realize, understand, notice...
    positive_emotion_word_count = models.IntegerField(default=0)
    negative_emotion_word_count = models.IntegerField(default=0)
    word_count = models.IntegerField(default=0)

    # Extracted entities (JSON list)
    entities_json = models.TextField(default='[]')

    # AI-generated reflection (optional)
    ai_reflection = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Entry by {self.user.username} on {self.created_at.date()}"

    @property
    def entities(self):
        return json.loads(self.entities_json)

    @entities.setter
    def entities(self, value):
        self.entities_json = json.dumps(value)

    @property
    def cognitive_processing_score(self):
        """
        Combined score of causal + insight words per 100 words.
        Higher = more active meaning-making (Pennebaker, 1997).
        """
        if self.word_count == 0:
            return 0.0
        return round(((self.causal_word_count + self.insight_word_count) / self.word_count) * 100, 2)


# ─────────────────────────────────────────────────────────────
# FEATURE 1: OLAP EMOTIONAL DATA WAREHOUSE
# Fact table with dimensional keys for multi-axis analytics
# ─────────────────────────────────────────────────────────────

class EmotionalFact(models.Model):
    """
    OLAP-style fact table. Each journal entry creates one fact row.
    Designed for GROUP BY queries across Time × Topic × Sentiment dimensions.

    Architecture note: In production, this would live in a columnar store
    (e.g., ClickHouse, DuckDB) but for portability we use a separate SQLite
    database (see DATABASES['analytics'] in settings.py).
    """
    # Foreign key to source entry
    entry = models.OneToOneField(JournalEntry, on_delete=models.CASCADE, related_name='fact')

    # ── Time dimension ──
    dim_year = models.IntegerField()
    dim_month = models.IntegerField()
    dim_week_of_year = models.IntegerField()
    dim_day_of_week = models.IntegerField()   # 0=Mon, 6=Sun
    dim_hour = models.IntegerField()

    # ── Topic dimension (top entity category) ──
    dim_topic = models.CharField(max_length=100, default='uncategorized')

    # ── Sentiment measures ──
    measure_valence = models.FloatField(default=0.0)
    measure_arousal = models.FloatField(default=0.0)
    measure_cognitive_score = models.FloatField(default=0.0)
    measure_word_count = models.IntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=['dim_year', 'dim_month']),
            models.Index(fields=['dim_week_of_year']),
            models.Index(fields=['dim_topic']),
            models.Index(fields=['dim_day_of_week']),
        ]

    def __str__(self):
        return f"Fact({self.entry_id}) — {self.dim_topic} / valence={self.measure_valence}"


# ─────────────────────────────────────────────────────────────
# FEATURE 2: ENTITY RELATIONSHIP GRAPH
# Graph nodes + edges to map how topics connect in the user's mind
# ─────────────────────────────────────────────────────────────

class EntityNode(models.Model):
    """
    A named concept extracted from journal entries (person, place, topic, emotion).
    Acts as a vertex in the user's personal semantic graph.
    """
    CATEGORY_CHOICES = [
        ('person', 'Person'),
        ('place', 'Place'),
        ('topic', 'Topic'),
        ('emotion', 'Emotion'),
        ('memory', 'Memory'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='entity_nodes')
    label = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')

    # Aggregate emotional charge on this node
    total_valence = models.FloatField(default=0.0)
    mention_count = models.IntegerField(default=0)

    first_mentioned = models.DateTimeField(auto_now_add=True)
    last_mentioned = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'label')

    def __str__(self):
        return f"{self.label} ({self.category})"

    @property
    def average_valence(self):
        if self.mention_count == 0:
            return 0.0
        return round(self.total_valence / self.mention_count, 3)


class EntityEdge(models.Model):
    """
    A weighted edge between two EntityNodes.
    Weight increases each time both nodes co-occur in the same entry.
    Enables graph traversal: "What does 'holidays' connect to emotionally?"
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='entity_edges')
    source = models.ForeignKey(EntityNode, on_delete=models.CASCADE, related_name='edges_out')
    target = models.ForeignKey(EntityNode, on_delete=models.CASCADE, related_name='edges_in')
    weight = models.IntegerField(default=1)
    co_valence = models.FloatField(default=0.0)  # avg valence when both appear together

    class Meta:
        unique_together = ('user', 'source', 'target')

    def __str__(self):
        return f"{self.source.label} → {self.target.label} (w={self.weight})"


# ─────────────────────────────────────────────────────────────
# FEATURE 3: LINGUISTIC PROFILE (NLP PIPELINE OUTPUT)
# Tracks cognitive word usage over time (Pennebaker framework)
# ─────────────────────────────────────────────────────────────

class LinguisticProfile(models.Model):
    """
    Aggregate linguistic profile built up over all entries.
    Updated incrementally with each new journal entry.
    Tracks the linguistic shift from raw grief → meaning-making.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='linguistic_profile')

    # Rolling averages (updated on each new entry)
    avg_causal_ratio = models.FloatField(default=0.0)       # causal words per 100
    avg_insight_ratio = models.FloatField(default=0.0)      # insight words per 100
    avg_cognitive_score = models.FloatField(default=0.0)    # combined

    # Peak and trend
    peak_cognitive_score = models.FloatField(default=0.0)
    baseline_valence = models.FloatField(default=0.0)       # first 3 entries avg

    # Healing stage (derived from linguistic shift research)
    STAGE_CHOICES = [
        ('raw', 'Raw Grief'),
        ('processing', 'Processing'),
        ('meaning_making', 'Meaning Making'),
        ('integration', 'Integration'),
    ]
    healing_stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default='raw')

    total_entries_analyzed = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user.username}) — stage={self.healing_stage}"

    def update_stage(self):
        """
        Derive healing stage from cognitive processing score.
        Based on: 'Effects of expressive writing and use of cognitive words
        on meaning making and post-traumatic growth' (2019).
        """
        score = self.avg_cognitive_score
        if score < 1.5:
            self.healing_stage = 'raw'
        elif score < 3.0:
            self.healing_stage = 'processing'
        elif score < 5.0:
            self.healing_stage = 'meaning_making'
        else:
            self.healing_stage = 'integration'
