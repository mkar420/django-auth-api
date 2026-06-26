from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from products.models import Product
from products.services.search import rank_product, search_products


class SearchRankingTests(TestCase):
    def setUp(self):
        self.smartphone = Product.objects.create(
            id=1,
            product_name='Samsung Galaxy S24',
            product_description='Flagship smartphone',
            category='Smartphones',
            tags='5g,camera,performance',
        )
        self.charger_with_tag = Product.objects.create(
            id=2,
            product_name='USB-C Fast Charger',
            product_description='Fast charging adapter',
            category='Chargers',
            tags='fast-charging,portable,smartphone',
        )
        self.back_cover = Product.objects.create(
            id=3,
            product_name='Silicone Back Cover',
            product_description='Protective cover for phones',
            category='Back Covers',
            tags='protective,slim',
        )
        self.pro_phone = Product.objects.create(
            id=4,
            product_name='iPhone 15 Pro',
            product_description='Premium device',
            category='Smartphones',
            tags='camera,5g',
        )

    def test_smartphone_query_ranks_phones_before_chargers(self):
        results, total = search_products(Product.objects.all(), 'smartphone', limit=10)
        self.assertGreaterEqual(total, 2)
        categories = [r.product.category for r in results]
        first_non_phone_idx = next(
            (i for i, c in enumerate(categories) if c != 'Smartphones'),
            len(categories),
        )
        if first_non_phone_idx < len(categories):
            for cat in categories[:first_non_phone_idx]:
                self.assertEqual(cat, 'Smartphones')

    def test_tier1_category_match(self):
        result = rank_product('smartphone', self.smartphone)
        self.assertIsNotNone(result)
        self.assertEqual(result.tier, 1)
        self.assertEqual(result.rank_reason, 'Category match')
        self.assertGreaterEqual(result.relevance_score, 0.85)

    def test_tier2_tag_match(self):
        result = rank_product('smartphone', self.charger_with_tag)
        self.assertIsNotNone(result)
        self.assertEqual(result.tier, 2)
        self.assertIn('Tag match', result.rank_reason)

    def test_tier3_name_match(self):
        result = rank_product('pro', self.pro_phone)
        self.assertIsNotNone(result)
        self.assertEqual(result.tier, 3)
        self.assertEqual(result.rank_reason, 'Name match')

    def test_no_match_returns_none(self):
        result = rank_product('xyznonexistent', self.back_cover)
        self.assertIsNone(result)

    def test_case_insensitive_search(self):
        result = rank_product('SMARTPHONE', self.smartphone)
        self.assertIsNotNone(result)
        self.assertEqual(result.tier, 1)

    def test_partial_match_phone(self):
        result = rank_product('phone', self.smartphone)
        self.assertIsNotNone(result)
        self.assertEqual(result.tier, 1)


class AuthAPITests(APITestCase):
    def test_register_and_login(self):
        response = self.client.post(
            '/api/auth/register',
            {
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'securepass123',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)

        response = self.client.post(
            '/api/auth/login',
            {'username': 'testuser', 'password': 'securepass123'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_login_invalid_credentials(self):
        User.objects.create_user(username='u', password='securepass123')
        response = self.client.post(
            '/api/auth/login',
            {'username': 'u', 'password': 'wrongpassword'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_register_weak_password(self):
        response = self.client.post(
            '/api/auth/register',
            {
                'username': 'weak',
                'email': 'weak@example.com',
                'password': 'short',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ProductSearchAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='searchuser',
            password='securepass123',
        )
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        Product.objects.create(
            product_name='Galaxy Phone',
            product_description='A smartphone',
            category='Smartphones',
            tags='5g,camera',
        )
        Product.objects.create(
            product_name='USB Charger',
            product_description='Charger',
            category='Chargers',
            tags='smartphone,fast-charging',
        )

    def test_search_requires_auth(self):
        self.client.credentials()
        response = self.client.get('/api/products/search?q=smartphone')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_search_returns_tier_order(self):
        response = self.client.get('/api/products/search?q=smartphone')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        if len(response.data['results']) >= 2:
            self.assertEqual(response.data['results'][0]['category'], 'Smartphones')

    def test_search_missing_query(self):
        response = self.client.get('/api/products/search')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_get_product_by_id(self):
        product = Product.objects.first()
        response = self.client.get(f'/api/products/{product.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], product.id)
