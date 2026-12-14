from django.db import connection, models
from django.db.utils import NotSupportedError


def reset_code_sequence(model: type[models.Model], field_name: str) -> None:
    """Reset a PostgreSQL code sequence so the next code starts at 1."""
    code_field = model._meta.get_field(field_name)
    if not isinstance(code_field, models.CharField):
        raise TypeError(f"{model.__name__}.{field_name} must be a CharField.")
    if not code_field.name.endswith("_code"):
        raise ValueError(f"{field_name!r} is not a code field name.")

    if connection.vendor != "postgresql":
        return

    sequence_name = f"{model._meta.db_table}_{code_field.name}_seq"
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT setval(%s::regclass, %s, false)",
            [sequence_name, 1],
        )


def generate_code(model: type[models.Model], field_name: str) -> str:
    code_field = model._meta.get_field(field_name)
    if not isinstance(code_field, models.CharField):
        raise TypeError(f"{model.__name__}.{field_name} must be a CharField.")
    if not code_field.name.endswith("_code"):
        raise ValueError(f"{field_name!r} is not a code field name.")

    if connection.vendor != "postgresql":
        raise NotSupportedError(
            "Code generation requires PostgreSQL sequences."
        )

    sequence_name = f"{model._meta.db_table}_{code_field.name}_seq"
    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval(%s::regclass)", [sequence_name])
        next_number = cursor.fetchone()[0]

    prefix = code_field.name.removesuffix("_code")
    return f"{prefix}-{next_number:06d}"
