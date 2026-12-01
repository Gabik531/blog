from django.conf import settings
from django.db import migrations, models


def assign_owner(apps, schema_editor):
    alias = schema_editor.connection.alias
    posts = apps.get_model("blogs", "BlogPost").objects.using(alias)
    unassigned = posts.filter(owner__isnull=True)
    if not unassigned.exists():
        return

    app, model = settings.AUTH_USER_MODEL.split(".")
    users = apps.get_model(app, model).objects.using(alias)
    owner = users.filter(is_superuser=True).order_by("pk").first()
    if owner is None:
        owner = users.order_by("pk").first()
    if owner is None:
        owner = users.create(
            username="legacy_author", is_active=False, password="!",
        )
    unassigned.update(owner_id=owner.pk)


class Migration(migrations.Migration):
    dependencies = [
        ("blogs", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="blogpost",
            name="owner",
            field=models.ForeignKey(
                settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                verbose_name="Автор", null=True,
            ),
        ),
        migrations.RunPython(assign_owner, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="blogpost",
            name="owner",
            field=models.ForeignKey(
                settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                verbose_name="Автор",
            ),
        ),
    ]
