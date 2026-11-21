import random
from django.utils import timezone
from django.db import transaction
from .models import Application, ApplicationStatusHistory, InteroperabilityLog
from documents.models import Document
from accounts.models import CitizenProfile


class InteroperabilityService:
    """
    Centralized Service Layer for OneGov Interoperability and Data Sharing.
    Facilitates seamless, authenticated data exchange between departments,
    DigiLocker document reuse, and audit logging.
    """

    @staticmethod
    def get_citizen_profile_snapshot(user):
        """
        Retrieves centralized citizen demographics from the Single Citizen Identity Grid.
        """
        profile = getattr(user, 'citizen_profile', None)
        if not profile:
            return {}

        return {
            'full_name': profile.display_name,
            'email': user.email,
            'phone_number': profile.phone_number or '',
            'aadhaar_number': profile.aadhaar_number or '',
            'masked_aadhaar': profile.masked_aadhaar,
            'date_of_birth': profile.date_of_birth.strftime('%Y-%m-%d') if profile.date_of_birth else '',
            'gender': profile.gender or '',
            'father_or_spouse_name': profile.father_or_spouse_name or '',
            'address_line': profile.address_line or '',
            'district': profile.district or '',
            'state': profile.state or 'National Capital Territory of Delhi',
            'pincode': profile.pincode or '',
            'annual_income': str(profile.annual_income),
            'category': profile.category or 'General',
            'education_level': profile.education_level or '',
            'occupation': profile.occupation or '',
            'institution_or_employer': profile.institution_or_employer or '',
            'digilocker_linked': profile.digilocker_linked,
        }

    @staticmethod
    def get_document_reusability_status(user, service):
        """
        Calculates which required documents are already available in the citizen's
        central repository and can be reused without re-uploading.
        """
        required_types = service.required_document_types or []
        user_docs = Document.objects.filter(citizen=user)
        
        available_docs = {}
        for doc in user_docs:
            if doc.document_type not in available_docs:
                available_docs[doc.document_type] = []
            available_docs[doc.document_type].append(doc)

        matched_reusable = []
        missing_docs = []

        for req_type in required_types:
            if req_type in available_docs and available_docs[req_type]:
                matched_reusable.append({
                    'type': req_type,
                    'document': available_docs[req_type][0],
                    'available': True
                })
            else:
                missing_docs.append(req_type)

        return {
            'matched_reusable': matched_reusable,
            'missing_docs': missing_docs,
            'all_user_documents': user_docs,
        }

    @staticmethod
    @transaction.atomic
    def process_application_submission(user, service, form_data, selected_doc_ids, new_files=None):
        """
        Creates an application while demonstrating cross-departmental data sharing:
        - Pre-populates common demographic fields from Centralized Citizen Profile
        - Reuses documents from Citizen Repository
        - Logs simulated API interop transactions between departments
        """
        profile = user.citizen_profile
        snapshot = InteroperabilityService.get_citizen_profile_snapshot(user)
        
        # Merge service-specific submitted form fields
        merged_data = {
            'common_demographics': snapshot,
            'service_specific': form_data,
        }

        # Calculate duplicate data reduction metric
        reused_count = len([v for v in snapshot.values() if v])

        # Create application instance
        application = Application.objects.create(
            citizen=user,
            department=service.department,
            service=service,
            status='SUBMITTED',
            applicant_data=merged_data,
            reused_fields_count=reused_count,
            admin_remarks="Application submitted successfully via OneGov Central Gateway."
        )

        # Attach reusable documents selected
        selected_docs = Document.objects.filter(id__in=selected_doc_ids, citizen=user)
        for doc in selected_docs:
            application.documents.add(doc)
            doc.reuse_count += 1
            doc.save()

        # Handle any newly uploaded documents and store in reusable repository
        if new_files:
            for field_name, uploaded_file in new_files.items():
                # Derive document type from field_name or default
                doc_type = 'Other Supporting Document'
                for dt_choice, _ in Document.DOCUMENT_TYPE_CHOICES:
                    if dt_choice.lower() in field_name.lower():
                        doc_type = dt_choice
                        break

                new_doc = Document.objects.create(
                    citizen=user,
                    document_type=doc_type,
                    title=f"{service.name} - {doc_type}",
                    file=uploaded_file,
                    is_reusable=True,
                    reuse_count=1,
                    issued_by=f"Uploaded via {service.department.name}"
                )
                application.documents.add(new_doc)

        # Create Initial Status History
        ApplicationStatusHistory.objects.create(
            application=application,
            status='SUBMITTED',
            stage_title='Application Submitted & Authenticated',
            remarks=f'Application {application.application_id} received. {reused_count} profile parameters verified via Central Identity Hub.',
            updated_by=user
        )

        # Simulate & Record Interoperability API Exchanges
        target_dept = service.department.name

        # 1. Identity Pull
        InteroperabilityLog.objects.create(
            application=application,
            source_department="Identity Services (UIDAI)",
            target_department=target_dept,
            action_type="IDENTITY_AUTH",
            status="SUCCESS",
            latency_ms=random.randint(65, 140),
            details=f"Citizen {user.username} Aadhaar token authenticated and demographics passed to {target_dept}."
        )

        # 2. Document Pull if reused
        if selected_docs.exists():
            InteroperabilityLog.objects.create(
                application=application,
                source_department="DigiLocker Central Vault",
                target_department=target_dept,
                action_type="DIGILOCKER_PULL",
                status="SUCCESS",
                latency_ms=random.randint(90, 180),
                details=f"Retrieved {selected_docs.count()} reusable cryptographic document(s) for verification."
            )

        # 3. Department-specific cross-checks
        if service.department.code == 'EDUCATION':
            InteroperabilityLog.objects.create(
                application=application,
                source_department="Revenue Department",
                target_department="Education Department",
                action_type="INCOME_VERIFY",
                status="SUCCESS",
                latency_ms=random.randint(110, 210),
                details="Verified family income threshold against Central Revenue database automatically."
            )
        elif service.department.code == 'TRANSPORT':
            InteroperabilityLog.objects.create(
                application=application,
                source_department="Identity Services",
                target_department="Transport Department",
                action_type="IDENTITY_AUTH",
                status="SUCCESS",
                latency_ms=random.randint(70, 150),
                details="Citizen biometrics and permanent address synced with Sarathi/Vahan database."
            )
        elif service.department.code == 'HEALTH':
            InteroperabilityLog.objects.create(
                application=application,
                source_department="Revenue Department",
                target_department="Health & Family Welfare",
                action_type="HEALTH_ABHA_LINK",
                status="SUCCESS",
                latency_ms=random.randint(80, 160),
                details="Socio-economic caste and income validated for Ayushman Bharat PM-JAY eligibility."
            )

        return application

    @staticmethod
    @transaction.atomic
    def update_application_status(application, new_status, remarks, officer_user):
        """
        Updates status, records timeline entry, and triggers cross-department notifications.
        """
        old_status = application.status
        application.status = new_status
        application.admin_remarks = remarks
        application.reviewed_by = officer_user
        application.reviewed_at = timezone.now()
        application.save()

        # Add to timeline history
        stage_titles = {
            'SUBMITTED': 'Resubmitted for Scrutiny',
            'UNDER_REVIEW': 'Departmental Scrutiny & Field Verification',
            'APPROVED': 'Approved & Digital Certificate Dispatched',
            'REJECTED': 'Application Rejected / Non-Compliant',
        }

        ApplicationStatusHistory.objects.create(
            application=application,
            status=new_status,
            stage_title=stage_titles.get(new_status, f'Status updated to {new_status}'),
            remarks=remarks,
            updated_by=officer_user
        )

        # Cross-department interoperability sync if approved
        if new_status == 'APPROVED':
            # Example: Income certificate approval updates citizen's verified income in central profile!
            if application.service.code == 'REV_INCOME_CERT':
                income_val = application.applicant_data.get('service_specific', {}).get('certified_income')
                if income_val and hasattr(application.citizen, 'citizen_profile'):
                    try:
                        application.citizen.citizen_profile.annual_income = float(income_val)
                        application.citizen.citizen_profile.save()
                    except (ValueError, TypeError):
                        pass

            InteroperabilityLog.objects.create(
                application=application,
                source_department=application.department.name,
                target_department="National Citizen Registry",
                action_type="PROFILE_FETCH",
                status="SUCCESS",
                latency_ms=random.randint(80, 140),
                details=f"Service approval broadcast. Digital token issued for {application.service.name}."
            )

        return application
