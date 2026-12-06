from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
import csv
import io

from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .models import BeneficiaryProfile
from .serializers import (
    BeneficiaryListSerializer,
    BeneficiaryDetailSerializer,
    BeneficiaryRegistrationSerializer,
)
from .filters import BeneficiaryFilter
from apps.interventions.services import BeneficiaryIngestionService
from apps.core.permissions import IsAnalystOrAbove


# --- Existing List & Detail Views ---
class BeneficiaryListView(generics.ListAPIView):
    serializer_class = BeneficiaryListSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = BeneficiaryFilter
    search_fields = ['fubt', 'ward', 'primary_value_chain']
    ordering_fields = ['created_at', 'county_code', 'age_cohort']

    @extend_schema(
        tags=['Beneficiaries'],
        summary='List beneficiaries',
        parameters=[
            OpenApiParameter('county', OpenApiTypes.STR),
            OpenApiParameter('ward', OpenApiTypes.STR),
            OpenApiParameter('gender', OpenApiTypes.STR, enum=['M', 'F', 'O']),
            OpenApiParameter('age_cohort', OpenApiTypes.STR, enum=['YOUTH', 'ADULT', 'SENIOR']),
            OpenApiParameter('value_chain', OpenApiTypes.STR),
            OpenApiParameter('kyc_status', OpenApiTypes.STR, enum=['PENDING', 'VERIFIED', 'REJECTED']),
        ],
    )
    def get_queryset(self):
        qs = BeneficiaryProfile.objects.all()
        if self.request.user.role == 'COUNTY_OFFICER' and self.request.user.county_code:
            qs = qs.filter(county_code=self.request.user.county_code)
        return qs


class BeneficiaryDetailView(generics.RetrieveAPIView):
    serializer_class = BeneficiaryDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'fubt'
    queryset = BeneficiaryProfile.objects.all()

    @extend_schema(tags=['Beneficiaries'], summary='Get beneficiary detail')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


# --- NEW: Register a single beneficiary + optional intervention ---
class RegisterBeneficiaryView(APIView):
    permission_classes = [IsAuthenticated, IsAnalystOrAbove]

    @extend_schema(
        tags=['Beneficiaries'],
        summary='Register a beneficiary + optionally link an intervention',
        description=(
            'Encrypts PII into the Identity Vault, generates the FUBT, '
            'creates a BeneficiaryProfile, and optionally logs a DeliveryEvent.'
        ),
        request=BeneficiaryRegistrationSerializer,
        responses={201: OpenApiTypes.OBJECT},
    )
    def post(self, request):
        serializer = BeneficiaryRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            profile, event = BeneficiaryIngestionService.register_and_link(
                serializer.validated_data
            )
            return Response({
                'message': 'Beneficiary registered successfully',
                'fubt': profile.fubt,
                'intervention_linked': event is not None,
                'event_id': str(event.id) if event else None,
            }, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': f'Registration failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# --- NEW: Bulk CSV Upload of Beneficiaries ---
class BulkUploadBeneficiariesView(APIView):
    permission_classes = [IsAuthenticated, IsAnalystOrAbove]
    parser_classes = [MultiPartParser, FormParser]

    REQUIRED_COLUMNS = {'full_name', 'county_code'}
    OPTIONAL_COLUMNS = {
        'national_id', 'phone', 'dob', 'ward', 'gender', 'age_cohort',
        'value_chain', 'kiamis_status', 'intervention_code',
        'quantity', 'unit', 'batch_number', 'event_date', 'notes',
    }

    @extend_schema(
        tags=['Beneficiaries'],
        summary='Bulk upload beneficiaries via CSV',
        description=(
            'Upload a CSV file with columns: full_name, county_code (required), '
            'and any of: national_id, phone, dob, ward, gender, age_cohort, '
            'value_chain, kiamis_status, intervention_code, quantity, unit, '
            'batch_number, event_date, notes.'
        ),
    )
    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file provided. Use "file" key in form-data.'}, status=400)

        if not file.name.endswith('.csv'):
            return Response({'error': 'Only .csv files are supported.'}, status=400)

        try:
            decoded = file.read().decode('utf-8-sig')
        except UnicodeDecodeError:
            return Response({'error': 'File must be UTF-8 encoded.'}, status=400)

        reader = csv.DictReader(io.StringIO(decoded))
        headers = set(reader.fieldnames or [])

        missing = self.REQUIRED_COLUMNS - headers
        if missing:
            return Response({
                'error': f'Missing required columns: {", ".join(missing)}'
            }, status=400)

        # Parse rows
        success_count = 0
        error_rows = []
        for row_num, row in enumerate(reader, start=2):  # start=2 because header is row 1
            try:
                # Clean data
                cleaned = {k: (v.strip() if isinstance(v, str) else v) for k, v in row.items() if k}
                if not cleaned.get('county_code'):
                    raise ValueError('county_code is empty')

                BeneficiaryIngestionService.register_and_link(cleaned)
                success_count += 1
            except Exception as e:
                error_rows.append({
                    'row': row_num,
                    'full_name': row.get('full_name', '?'),
                    'error': str(e),
                })

        return Response({
            'message': f'Upload complete. {success_count} created, {len(error_rows)} failed.',
            'success_count': success_count,
            'error_count': len(error_rows),
            'errors': error_rows[:50],  # truncate to 50 for response size
        }, status=status.HTTP_200_OK)