# Threads, part 3: drop the old media/repost/title fields and PostMedia, add the constraints.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('posts', '0004_threads_data'),
    ]

    operations = [
        migrations.RemoveIndex(
            model_name='postmedia',
            name='posts_postm_post_id_857b22_idx',
        ),
        migrations.RemoveIndex(
            model_name='post',
            name='posts_post_post_ty_83ef6a_idx',
        ),
        migrations.AlterField(
            model_name='post',
            name='content',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddConstraint(
            model_name='post',
            constraint=models.CheckConstraint(condition=models.Q(('kind', 'reply'), models.Q(('reply_to__isnull', True), ('root__isnull', True)), _connector='OR'), name='post_only_replies_have_parent'),
        ),
        migrations.AddConstraint(
            model_name='post',
            constraint=models.CheckConstraint(condition=models.Q(('kind', 'quote'), ('quote_of__isnull', True), _connector='OR'), name='post_only_quotes_quote'),
        ),
        migrations.AddConstraint(
            model_name='post',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('kind', 'repost'), ('repost_of__isnull', False)), models.Q(models.Q(('kind', 'repost'), _negated=True), ('repost_of__isnull', True)), _connector='OR'), name='post_repost_has_target'),
        ),
        migrations.AddConstraint(
            model_name='post',
            constraint=models.UniqueConstraint(condition=models.Q(('is_deleted', False), ('kind', 'repost')), fields=('author', 'repost_of'), name='post_one_repost_per_author'),
        ),
        migrations.RemoveField(
            model_name='postmedia',
            name='post',
        ),
        migrations.RemoveField(
            model_name='post',
            name='image_file',
        ),
        migrations.RemoveField(
            model_name='post',
            name='image_url',
        ),
        migrations.RemoveField(
            model_name='post',
            name='original_post',
        ),
        migrations.RemoveField(
            model_name='post',
            name='post_type',
        ),
        migrations.RemoveField(
            model_name='post',
            name='title',
        ),
        migrations.RemoveField(
            model_name='post',
            name='video_file',
        ),
        migrations.RemoveField(
            model_name='post',
            name='video_url',
        ),
        migrations.DeleteModel(
            name='PostMedia',
        ),
    ]
