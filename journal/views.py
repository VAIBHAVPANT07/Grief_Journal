"""
views.py — Grief Journal Views
"""

import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import JournalEntry, LinguisticProfile, EntityNode
from .nlp_pipeline import run_pipeline
from .analytics import (
    get_valence_over_time,
    get_valence_by_day_of_week,
    get_topic_valence_matrix,
    get_weekly_cognitive_trend,
    get_entity_graph_data,
    generate_olap_insight,
)


def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'journal/landing.html')


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'journal/register.html', {'form': form})


@login_required
def dashboard(request):
    user = request.user
    recent_entries = JournalEntry.objects.filter(user=user)[:5]
    entry_count = JournalEntry.objects.filter(user=user).count()

    try:
        profile = LinguisticProfile.objects.get(user=user)
    except LinguisticProfile.DoesNotExist:
        profile = None

    insight = generate_olap_insight(user)
    valence_series = get_valence_over_time(user)
    day_data = get_valence_by_day_of_week(user)
    cognitive_trend = get_weekly_cognitive_trend(user)

    context = {
        'recent_entries': recent_entries,
        'entry_count': entry_count,
        'profile': profile,
        'insight': insight,
        'valence_series_json': json.dumps(valence_series),
        'day_data_json': json.dumps(day_data),
        'cognitive_trend_json': json.dumps(cognitive_trend),
    }
    return render(request, 'journal/dashboard.html', context)


@login_required
def new_entry(request):
    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        if body:
            entry = JournalEntry.objects.create(user=request.user, body=body)
            run_pipeline(entry)
            return redirect('entry_detail', pk=entry.pk)
    return render(request, 'journal/new_entry.html')


@login_required
def entry_detail(request, pk):
    entry = get_object_or_404(JournalEntry, pk=pk, user=request.user)
    return render(request, 'journal/entry_detail.html', {'entry': entry})


@login_required
def entry_list(request):
    entries = JournalEntry.objects.filter(user=request.user)
    return render(request, 'journal/entry_list.html', {'entries': entries})


@login_required
def analytics_view(request):
    user = request.user
    topic_data = get_topic_valence_matrix(user)
    cognitive_trend = get_weekly_cognitive_trend(user)
    graph_data = get_entity_graph_data(user)

    try:
        profile = LinguisticProfile.objects.get(user=user)
    except LinguisticProfile.DoesNotExist:
        profile = None

    context = {
        'topic_data_json': json.dumps(topic_data),
        'cognitive_trend_json': json.dumps(cognitive_trend),
        'graph_data_json': json.dumps(graph_data),
        'profile': profile,
    }
    return render(request, 'journal/analytics.html', context)


@login_required
def graph_view(request):
    graph_data = get_entity_graph_data(request.user)
    return render(request, 'journal/graph.html', {
        'graph_data_json': json.dumps(graph_data),
    })


@login_required
def api_graph_data(request):
    data = get_entity_graph_data(request.user)
    return JsonResponse(data)
