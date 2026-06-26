from django.db import models


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Smartphones', 'Smartphones'),
        ('Chargers', 'Chargers'),
        ('Back Covers', 'Back Covers'),
    ]

    product_name = models.CharField(max_length=255, db_index=True)
    product_description = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, db_index=True)
    tags = models.TextField(help_text='Comma-separated tags')

    class Meta:
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['product_name']),
        ]
        ordering = ['id']

    def tag_list(self):
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]

    def __str__(self):
        return self.product_name
