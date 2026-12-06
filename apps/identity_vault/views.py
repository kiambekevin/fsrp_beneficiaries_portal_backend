from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from apps.core.permissions import IsDataProtectionOfficer
from .services import IdentityVaultService
from .serializers import (
    IdentityCreateSerializer,
    IdentityResponseSerializer,
    RedactRequestSerializer,
)

from rest_framework.permissions import IsAuthenticated
from apps.core.privacy import mask_sensitive_data

ALLOWED_PII_ROLES = ['ADMIN', 'DPO', 'NATIONAL_OFFICER', 'COUNTY_OFFICER']

class TokenizeIdentityView(APIView):
    permission_classes = [IsDataProtectionOfficer]

    @extend_schema(
        tags=['Identity Vault'],
        summary='Tokenize PII (DPO only)',
        description='Encrypts national ID, phone, and name, stores in vault, and returns FUBT.',
        request=IdentityCreateSerializer,
        responses={201: OpenApiTypes.OBJECT},
        examples=[
            OpenApiExample(
                'Tokenize Request',
                value={
                    'national_id': '28451902',
                    'phone': '+254712345678',
                    'full_name': 'Wanjiku Muthoni Kamau',
                    'county_code': 'NYR',
                    'dob': '1985-06-15',
                },
                request_only=True,
            ),
            OpenApiExample(
                'Tokenize Response',
                value={'fubt': 'FSRP-KE-NYR-A1B2C3D4E5', 'status': 'created'},
                response_only=True,
            ),
        ],
    )
    def post(self, request):
        serializer = IdentityCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            fubt = IdentityVaultService.store_identity(**serializer.validated_data)
            return Response({'fubt': fubt, 'status': 'created'}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# class RetrieveIdentityView(APIView):
#     permission_classes = [IsDataProtectionOfficer]

#     @extend_schema(
#         tags=['Identity Vault'],
#         summary='Retrieve decrypted PII by FUBT (DPO only)',
#         description='Returns the decrypted identity record. Every access is logged.',
#         responses={200: IdentityResponseSerializer, 404: OpenApiTypes.OBJECT},
#     )
#     def get(self, request, fubt):
#         identity = IdentityVaultService.get_identity(fubt)
#         if not identity:
#             return Response({'error': 'Not found or redacted'}, status=status.HTTP_404_NOT_FOUND)
#         return Response(IdentityResponseSerializer(identity).data)


class RetrieveIdentityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, fubt):
        # 1. Check Role
        if request.user.role not in ALLOWED_PII_ROLES:
            return Response(
                {"error": "You do not have permission to view PII."}, 
                status=403
            )

        # 2. County Restriction (County officers can only view their county)
        if request.user.role == 'COUNTY_OFFICER':
            from apps.beneficiaries.models import BeneficiaryProfile
            profile = BeneficiaryProfile.objects.filter(fubt=fubt).first()
            if profile and profile.county_code != request.user.county_code:
                return Response(
                    {"error": "You can only view beneficiaries in your assigned county."}, 
                    status=403
                )

        # 3. Fetch and return identity
        identity = IdentityVaultService.get_identity(fubt)
        if not identity:
            return Response({"error": "Not found or redacted"}, status=404)
        
        # 4. Decide masking based on role
        # National Officers and Admins see raw PII; County officers see masked
        if request.user.role in ['ADMIN', 'NATIONAL_OFFICER']:
            return Response(identity) # raw
        
        # County officers get masked PII
        return Response({
            'fubt': identity['fubt'],
            'full_name': identity['full_name'],
            'national_id': mask_sensitive_data(identity['national_id']),
            'phone': mask_sensitive_data(identity['phone']),
        })





class LookupByNationalIdView(APIView):
    permission_classes = [IsDataProtectionOfficer]

    @extend_schema(
        tags=['Identity Vault'],
        summary='Lookup FUBT by national ID (DPO only)',
        parameters=[OpenApiTypes.STR],
    )
    def get(self, request, national_id):
        fubt = IdentityVaultService.lookup_by_identifier('NATIONAL_ID', national_id)
        if not fubt:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'fubt': fubt})


class RedactIdentityView(APIView):
    permission_classes = [IsDataProtectionOfficer]

    @extend_schema(
        tags=['Identity Vault'],
        summary='Redact PII (DPA Right to Erasure)',
        request=RedactRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request, fubt):
        IdentityVaultService.redact_identity(fubt)
        return Response({'status': 'redacted', 'fubt': fubt})