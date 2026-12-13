from django.db import connection
from django.db.utils import NotSupportedError


def generate_code(model, field_name, prefix):
    if connection.vendor != "postgresql":
        raise NotSupportedError(
            "Code generation requires PostgreSQL sequences."
        )

    sequence_name = f"{model._meta.db_table}_{field_name}_seq"
    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval(%s::regclass)", [sequence_name])
        next_number = cursor.fetchone()[0]

    return f"{prefix}-{next_number:06d}"
