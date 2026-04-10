"""
analytics.py — OLAP Query Layer for Grief Journal

Runs multi-dimensional aggregation queries over the EmotionalFact table.
Surfaces human-readable insights grounded in the data.
"""

from django.db.models import Avg, Count, Min, Max, F
from django.db.models.functions import TruncMonth, TruncWeek
import json


def get_valence_by_day_of_week(user):
    """
    Aggregate average valence by day of week.
    Returns: list of {day, avg_valence, entry_count}
    """
    from journal.models import EmotionalFact

    DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    results = (
        EmotionalFact.objects
        .filter(entry__user=user)
        .values('dim_day_of_week')
        .annotate(avg_valence=Avg('measure_valence'), entry_count=Count('id'))
        .order_by('dim_day_of_week')
    )

    return [
        {
            'day': DAY_NAMES[r['dim_day_of_week']],
            'day_index': r['dim_day_of_week'],
            'avg_valence': round(r['avg_valence'], 3),
            'entry_count': r['entry_count'],
        }
        for r in results
    ]


def get_valence_over_time(user, limit=30):
    """
    Returns valence time series for the last N entries.
    For sparkline / trend chart on dashboard.
    """
    from journal.models import JournalEntry

    entries = (
        JournalEntry.objects
        .filter(user=user, valence__isnull=False)
        .order_by('created_at')
        .values('created_at', 'valence', 'dominant_emotion')
    )[:limit]

    return [
        {
            'date': e['created_at'].strftime('%Y-%m-%d'),
            'valence': round(e['valence'], 3),
            'emotion': e['dominant_emotion'],
        }
        for e in entries
    ]


def get_topic_valence_matrix(user):
    """
    Cross-tab: for each topic, show average valence.
    OLAP slice: Topic dimension × Sentiment measure.
    """
    from journal.models import EmotionalFact

    results = (
        EmotionalFact.objects
        .filter(entry__user=user)
        .values('dim_topic')
        .annotate(
            avg_valence=Avg('measure_valence'),
            avg_cognitive=Avg('measure_cognitive_score'),
            entry_count=Count('id'),
        )
        .order_by('-entry_count')
    )

    return list(results)


def get_weekly_cognitive_trend(user):
    """
    Track cognitive processing score week-over-week.
    Rising trend = linguistic shift toward meaning-making.
    """
    from journal.models import EmotionalFact

    results = (
        EmotionalFact.objects
        .filter(entry__user=user)
        .values('dim_year', 'dim_week_of_year')
        .annotate(
            avg_cognitive=Avg('measure_cognitive_score'),
            avg_valence=Avg('measure_valence'),
            entry_count=Count('id'),
        )
        .order_by('dim_year', 'dim_week_of_year')
    )

    return [
        {
            'week_label': f"W{r['dim_week_of_year']}",
            'avg_cognitive': round(r['avg_cognitive'], 3),
            'avg_valence': round(r['avg_valence'], 3),
            'entry_count': r['entry_count'],
        }
        for r in results
    ]


def get_entity_graph_data(user, min_weight=1):
    """
    Build graph payload for visualization.
    Returns nodes + edges in a format ready for D3 force graph.
    """
    from journal.models import EntityNode, EntityEdge

    nodes = list(
        EntityNode.objects
        .filter(user=user)
        .values('id', 'label', 'category', 'mention_count', 'total_valence')
    )

    edges = list(
        EntityEdge.objects
        .filter(user=user, weight__gte=min_weight)
        .values('source_id', 'target_id', 'weight', 'co_valence')
    )

    # Compute avg_valence per node inline
    for n in nodes:
        n['avg_valence'] = round(n['total_valence'] / max(n['mention_count'], 1), 3)

    return {'nodes': nodes, 'edges': edges}


def generate_olap_insight(user):
    """
    Run an OLAP query and return a single human-readable insight string.
    This is the 'macro trend' insight that differentiates the app.
    """
    from journal.models import EmotionalFact, LinguisticProfile

    facts = EmotionalFact.objects.filter(entry__user=user)
    if not facts.exists():
        return None

    insights = []

    # Insight A: Day-of-week valence dip
    day_data = get_valence_by_day_of_week(user)
    if len(day_data) >= 3:
        min_day = min(day_data, key=lambda x: x['avg_valence'])
        max_day = max(day_data, key=lambda x: x['avg_valence'])
        diff = abs(max_day['avg_valence'] - min_day['avg_valence'])
        if diff > 0.1:
            insights.append(
                f"Your writing feels most difficult on {min_day['day']}s and most settled on {max_day['day']}s."
            )

    # Insight B: Topic with lowest valence
    topic_data = get_topic_valence_matrix(user)
    if topic_data:
        heavy_topic = min(topic_data, key=lambda x: x['avg_valence'])
        if heavy_topic['avg_valence'] < -0.1:
            insights.append(
                f"Writing about '{heavy_topic['dim_topic']}' tends to bring the heaviest feelings."
            )

    # Insight C: Cognitive score rising
    try:
        profile = LinguisticProfile.objects.get(user=user)
        if profile.total_entries_analyzed >= 5 and profile.avg_cognitive_score > 2.0:
            insights.append(
                f"Your writing is shifting — you're using more insight and causal language, a sign of active meaning-making."
            )
    except LinguisticProfile.DoesNotExist:
        pass

    return insights[0] if insights else "Keep writing — patterns will emerge as you continue your journey."
