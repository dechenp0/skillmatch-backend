# Hand-written migration for Stage 1 CV model changes.

import accounts.models
import django.core.files.storage
import pathlib
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="cvdocument",
            old_name="original_filename",
            new_name="original_name",
        ),
        migrations.RenameField(
            model_name="cvdocument",
            old_name="file_size",
            new_name="size",
        ),
        migrations.RenameField(
            model_name="cvdocument",
            old_name="extraction_status",
            new_name="status",
        ),
        migrations.RemoveField(
            model_name="cvdocument",
            name="page_count",
        ),
        migrations.RemoveField(
            model_name="cvdocument",
            name="error_message",
        ),
        migrations.RemoveField(
            model_name="cvdocument",
            name="is_current",
        ),
        migrations.AlterField(
            model_name="cvdocument",
            name="status",
            field=models.CharField(
                choices=[("uploaded", "Uploaded"), ("extracted", "Extracted"), ("failed", "Failed"), ("confirmed", "Confirmed")],
                default="uploaded",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="cvdocument",
            name="file",
            field=models.FileField(
                storage=django.core.files.storage.FileSystemStorage(
                    location=pathlib.PureWindowsPath("C:/Users/LENOVO/Projects/SkillMatchProject/MyProject/skillmatch/Backend/private_media")
                ),
                upload_to=accounts.models.cv_upload_path,
            ),
        ),
    ]
