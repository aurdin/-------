from unittest.mock import patch

from django.test import SimpleTestCase

from apps.prices.import_service import _catalog_article_keys, analyze_csv


class PriceCatalogArticleImportTests(SimpleTestCase):
    def test_catalog_lookup_uses_product_prd_article_field(self):
        with patch("apps.prices.import_service.apps.get_model") as get_model:
            product_model = get_model.return_value
            product_model._meta.get_field.return_value = object()
            product_model.objects.annotate.return_value.filter.return_value.values_list.return_value = [
                "80251",
            ]

            result = _catalog_article_keys({"80251", "UNKNOWN"})

        product_model._meta.get_field.assert_called_once_with("prd_article")
        self.assertEqual(result, {"80251"})

    def test_csv_import_marks_unknown_catalog_article(self):
        content = "article;amount\n80251;159.86\nUNKNOWN;10.00\n".encode("utf-8-sig")

        with patch(
            "apps.prices.import_service._catalog_article_keys",
            return_value={"80251"},
        ):
            preview = analyze_csv(content)

        unknown_row = preview["rows"][1]
        self.assertIn(
            "Article was not found in the product catalog.", unknown_row["errors"]
        )
        self.assertEqual(preview["valid_count"], 1)
