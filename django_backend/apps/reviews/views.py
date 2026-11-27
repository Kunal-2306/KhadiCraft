from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import serializers

from apps.utils import success_response, error_response, upload_file
from apps.orders.models import Order
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.name', read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'user', 'user_name', 'product', 'order',
            'rating', 'title', 'review', 'images',
            'is_approved', 'is_featured', 'admin_reply', 'created_at',
        ]


class ProductReviewsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        reviews = Review.objects.filter(
            product_id=product_id, is_approved=True
        ).select_related('user')
        return success_response({'reviews': ReviewSerializer(reviews, many=True).data})


class ReviewCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        product_id = request.data.get('product_id')
        order_id = request.data.get('order_id')
        rating = request.data.get('rating')

        if not product_id or not rating:
            return error_response('product_id and rating are required.', status=422)

        try:
            rating = int(rating)
            if not 1 <= rating <= 5:
                raise ValueError
        except (ValueError, TypeError):
            return error_response('Rating must be between 1 and 5.', status=422)

        # Check already reviewed
        if Review.objects.filter(user=request.user, product_id=product_id).exists():
            return error_response('You have already reviewed this product.', status=422)

        # Must have purchased in delivered order
        if order_id:
            try:
                order = Order.objects.get(id=order_id, user=request.user, status='delivered')
                if not order.items.filter(product_id=product_id).exists():
                    return error_response('Product not found in this order.', status=422)
            except Order.DoesNotExist:
                return error_response('Order not found or not delivered.', status=404)

        images = []
        for img_file in request.FILES.getlist('images')[:3]:
            path = upload_file(img_file, 'reviews')
            images.append(path)

        review = Review.objects.create(
            user=request.user,
            product_id=product_id,
            order_id=order_id,
            rating=rating,
            title=request.data.get('title', ''),
            review=request.data.get('review', ''),
            images=images,
        )
        return success_response(
            {'review': ReviewSerializer(review).data},
            'Review submitted. It will be visible after admin approval.',
            201,
        )


class ReviewDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            review = Review.objects.get(id=pk, user=request.user)
        except Review.DoesNotExist:
            return error_response('Review not found.', status=404)

        for field in ('rating', 'title', 'review'):
            if field in request.data:
                setattr(review, field, request.data[field])

        review.is_approved = False  # re-approve after edit
        review.save()
        return success_response({'review': ReviewSerializer(review).data}, 'Review updated.')

    def delete(self, request, pk):
        try:
            review = Review.objects.get(id=pk, user=request.user)
        except Review.DoesNotExist:
            return error_response('Review not found.', status=404)
        review.delete()
        return success_response(message='Review deleted.')
