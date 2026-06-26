from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product
from .serializers import ProductCreateSerializer, ProductSerializer
from .services.search import search_products

SEARCH_PARAMS = [
    openapi.Parameter(
        'q',
        openapi.IN_QUERY,
        description='Search query (required). Example: smartphone',
        type=openapi.TYPE_STRING,
        required=True,
    ),
    openapi.Parameter(
        'limit',
        openapi.IN_QUERY,
        description='Max results to return (default 20, max 100)',
        type=openapi.TYPE_INTEGER,
        required=False,
    ),
    openapi.Parameter(
        'category_filter',
        openapi.IN_QUERY,
        description='Optional category: Smartphones, Chargers, Back Covers',
        type=openapi.TYPE_STRING,
        required=False,
    ),
]


class ProductSearchView(APIView):
    @swagger_auto_schema(manual_parameters=SEARCH_PARAMS)
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response(
                {'detail': 'Query parameter "q" is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            limit = int(request.query_params.get('limit', 20))
        except ValueError:
            return Response(
                {'detail': 'Limit must be an integer.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if limit < 1 or limit > 100:
            return Response(
                {'detail': 'Limit must be between 1 and 100.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        category_filter = request.query_params.get('category_filter')
        if category_filter:
            valid = [c[0] for c in Product.CATEGORY_CHOICES]
            if category_filter not in valid:
                return Response(
                    {'detail': f'category_filter must be one of: {", ".join(valid)}'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        queryset = Product.objects.all()
        ranked, total = search_products(
            queryset, query, limit=limit, category_filter=category_filter
        )

        results = [
            {
                'id': r.product.id,
                'product_name': r.product.product_name,
                'category': r.product.category,
                'tags': r.product.tag_list(),
                'relevance_score': r.relevance_score,
                'rank_reason': r.rank_reason,
            }
            for r in ranked
        ]

        return Response(
            {
                'query': query,
                'total_results': total,
                'results': results,
            }
        )


class ProductDetailView(APIView):
    def get(self, request, product_id):
        try:
            product = Product.objects.get(pk=product_id)
        except Product.DoesNotExist:
            return Response(
                {'detail': 'Product not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ProductSerializer(product).data)


class ProductByCategoryView(APIView):
    def get(self, request, category):
        valid = [c[0] for c in Product.CATEGORY_CHOICES]
        if category not in valid:
            return Response(
                {'detail': f'Category must be one of: {", ".join(valid)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        products = Product.objects.filter(category=category)
        return Response(ProductSerializer(products, many=True).data)


class ProductCreateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        product = serializer.save()
        return Response(
            ProductSerializer(product).data,
            status=status.HTTP_201_CREATED,
        )
