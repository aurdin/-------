from django.contrib.auth import get_user_model

from apps.catalog.models import Product
from apps.directory.common.models import Category, Group, Type
from apps.prices.models import Currency


def create_user(**overrides):
    User = get_user_model()

    data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123",
    }
    data.update(overrides)

    password = data.pop("password")

    user = User(**data)
    user.set_password(password)
    user.save()

    return user


def create_currency(**overrides):
    data = {
        "code": "UAH",
        "name": "Ukrainian Hryvnia",
        "symbol": "₴",
        "is_active": True,
    }
    data.update(overrides)

    return Currency.objects.create(**data)


def create_category(**overrides):
    if "name" in overrides:
        overrides["cat_name"] = overrides.pop("name")
    data = {"cat_name": "Тестовая категория"}
    data.update(overrides)
    cat_name = data.pop("cat_name")
    category, _ = Category.objects.get_or_create(cat_name=cat_name, defaults=data)
    return category


def create_group(**overrides):
    if "name" in overrides:
        overrides["grp_name"] = overrides.pop("name")
    data = {"grp_name": "Тестовая группа"}
    data.update(overrides)
    grp_name = data.pop("grp_name")
    group, _ = Group.objects.get_or_create(grp_name=grp_name, defaults=data)
    return group


def create_category_group(category=None, group=None, **overrides):
    if category is None:
        category = create_category()
    if group is None:
        group = create_group()
    return category, group


def create_type(**overrides):
    if "name" in overrides:
        overrides["typ_name"] = overrides.pop("name")
    data = {"typ_name": "Тестовый тип"}
    data.update(overrides)
    typ_name = data.pop("typ_name")
    type_obj, _ = Type.objects.get_or_create(typ_name=typ_name, defaults=data)
    return type_obj


def create_product(*, category=None, group=None, type=None, **overrides):
    if category is None:
        category = create_category()
    if group is None:
        group = create_group()
    if type is None:
        type = create_type()

    data = {
        "prd_article": "TEST-001",
        "category": category,
        "group": group,
        "type": type,
        "sales_unit": "шт.",
    }
    data.update(overrides)

    if "article" in data:
        data["prd_article"] = data.pop("article")

    return Product.objects.create(**data)

