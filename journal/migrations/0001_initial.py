from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='JournalEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('body', models.TextField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('valence', models.FloatField(blank=True, null=True)),
                ('arousal', models.FloatField(blank=True, null=True)),
                ('dominant_emotion', models.CharField(blank=True, max_length=50)),
                ('causal_word_count', models.IntegerField(default=0)),
                ('insight_word_count', models.IntegerField(default=0)),
                ('positive_emotion_word_count', models.IntegerField(default=0)),
                ('negative_emotion_word_count', models.IntegerField(default=0)),
                ('word_count', models.IntegerField(default=0)),
                ('entities_json', models.TextField(default='[]')),
                ('ai_reflection', models.TextField(blank=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='entries', to='auth.user')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='EmotionalFact',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('dim_year', models.IntegerField()),
                ('dim_month', models.IntegerField()),
                ('dim_week_of_year', models.IntegerField()),
                ('dim_day_of_week', models.IntegerField()),
                ('dim_hour', models.IntegerField()),
                ('dim_topic', models.CharField(default='uncategorized', max_length=100)),
                ('measure_valence', models.FloatField(default=0.0)),
                ('measure_arousal', models.FloatField(default=0.0)),
                ('measure_cognitive_score', models.FloatField(default=0.0)),
                ('measure_word_count', models.IntegerField(default=0)),
                ('entry', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='fact', to='journal.journalentry')),
            ],
        ),
        migrations.AddIndex(
            model_name='emotionalfact',
            index=models.Index(fields=['dim_year', 'dim_month'], name='journal_emo_dim_yea_idx'),
        ),
        migrations.AddIndex(
            model_name='emotionalfact',
            index=models.Index(fields=['dim_week_of_year'], name='journal_emo_dim_wee_idx'),
        ),
        migrations.AddIndex(
            model_name='emotionalfact',
            index=models.Index(fields=['dim_topic'], name='journal_emo_dim_top_idx'),
        ),
        migrations.AddIndex(
            model_name='emotionalfact',
            index=models.Index(fields=['dim_day_of_week'], name='journal_emo_dim_day_idx'),
        ),
        migrations.CreateModel(
            name='EntityNode',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('label', models.CharField(max_length=200)),
                ('category', models.CharField(choices=[('person', 'Person'), ('place', 'Place'), ('topic', 'Topic'), ('emotion', 'Emotion'), ('memory', 'Memory'), ('other', 'Other')], default='other', max_length=20)),
                ('total_valence', models.FloatField(default=0.0)),
                ('mention_count', models.IntegerField(default=0)),
                ('first_mentioned', models.DateTimeField(auto_now_add=True)),
                ('last_mentioned', models.DateTimeField(auto_now=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='entity_nodes', to='auth.user')),
            ],
        ),
        migrations.AlterUniqueTogether(
            name='entitynode',
            unique_together={('user', 'label')},
        ),
        migrations.CreateModel(
            name='EntityEdge',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('weight', models.IntegerField(default=1)),
                ('co_valence', models.FloatField(default=0.0)),
                ('source', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='edges_out', to='journal.entitynode')),
                ('target', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='edges_in', to='journal.entitynode')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='entity_edges', to='auth.user')),
            ],
        ),
        migrations.AlterUniqueTogether(
            name='entityedge',
            unique_together={('user', 'source', 'target')},
        ),
        migrations.CreateModel(
            name='LinguisticProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('avg_causal_ratio', models.FloatField(default=0.0)),
                ('avg_insight_ratio', models.FloatField(default=0.0)),
                ('avg_cognitive_score', models.FloatField(default=0.0)),
                ('peak_cognitive_score', models.FloatField(default=0.0)),
                ('baseline_valence', models.FloatField(default=0.0)),
                ('healing_stage', models.CharField(choices=[('raw', 'Raw Grief'), ('processing', 'Processing'), ('meaning_making', 'Meaning Making'), ('integration', 'Integration')], default='raw', max_length=20)),
                ('total_entries_analyzed', models.IntegerField(default=0)),
                ('last_updated', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='linguistic_profile', to='auth.user')),
            ],
        ),
    ]
