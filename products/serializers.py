from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            'id',
            'product_name',
            'product_description',
            'category',
            'tags',
        )

    def get_tags(self, obj):
        return obj.tag_list()


class ProductCreateSerializer(serializers.ModelSerializer):
    description = serializers.CharField(source='product_description')
    tags = serializers.ListField(child=serializers.CharField(), write_only=True)

    class Meta:
        model = Product
        fields = ('product_name', 'description', 'category', 'tags')

    def validate_category(self, value):
        valid = [c[0] for c in Product.CATEGORY_CHOICES]
        if value not in valid:
            raise serializers.ValidationError(
                f'Category must be one of: {", ".join(valid)}'
            )
        return value

    def create(self, validated_data):
        tags = validated_data.pop('tags', [])
        validated_data['tags'] = ','.join(tags)
        return super().create(validated_data)


class SearchResultSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    product_name = serializers.CharField()
    category = serializers.CharField()
    tags = serializers.ListField(child=serializers.CharField())
    relevance_score = serializers.FloatField()
    rank_reason = serializers.CharField()
