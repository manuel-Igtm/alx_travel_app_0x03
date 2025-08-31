from rest_framework import viewsets
from .models import Listing, Booking
from .serializers import ListingSerializer, BookingSerializer
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
from .models import Booking, Payment

class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer


class InitiatePaymentView(APIView):
    def post(self, request, booking_id):
        try:
            booking = Booking.objects.get(id=booking_id)
            amount = booking.listing.price

            url = f"{settings.CHAPA_BASE_URL}/transaction/initialize"
            headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}
            data = {
                "amount": str(amount),
                "currency": "ETB",
                "email": booking.user.email,
                "first_name": booking.user.first_name,
                "last_name": booking.user.last_name,
                "tx_ref": f"booking_{booking.id}",
                "callback_url": "http://localhost:8000/api/payments/verify/",
            }

            response = requests.post(url, json=data, headers=headers)
            res_data = response.json()

            if response.status_code == 200 and res_data.get("status") == "success":
                # Save Payment record
                Payment.objects.create(
                    booking=booking,
                    transaction_id=res_data["data"]["tx_ref"],
                    amount=amount,
                    status="Pending"
                )
                return Response({"checkout_url": res_data["data"]["checkout_url"]})
            return Response(res_data, status=status.HTTP_400_BAD_REQUEST)

        except Booking.DoesNotExist:
            return Response({"error": "Booking not found"}, status=status.HTTP_404_NOT_FOUND)


class VerifyPaymentView(APIView):
    def get(self, request, tx_ref):
        url = f"{settings.CHAPA_BASE_URL}/transaction/verify/{tx_ref}"
        headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}

        response = requests.get(url, headers=headers)
        res_data = response.json()

        try:
            payment = Payment.objects.get(transaction_id=tx_ref)
            if res_data.get("status") == "success":
                payment.status = "Completed"
            else:
                payment.status = "Failed"
            payment.save()
            return Response({"payment_status": payment.status})
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)