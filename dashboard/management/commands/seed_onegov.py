import datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.utils import timezone
from accounts.models import CitizenProfile
from departments.models import Department, GovernmentService
from documents.models import Document
from applications.models import Application, ApplicationStatusHistory, InteroperabilityLog


class Command(BaseCommand):
    help = 'Seeds initial government departments, services, admin & demo citizen accounts for OneGov platform.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Seeding OneGov Unified Platform Data..."))

        # 1. Create Departments
        departments_data = [
            {
                'name': 'Identity Services (UIDAI & DigiLocker)',
                'code': 'IDENTITY',
                'ministry': 'Ministry of Electronics & Information Technology',
                'description': 'Centralized Aadhaar identity authentication, demographic updates, and digital credential verification.',
                'icon': 'fa-fingerprint',
                'badge_color': '#003366',
                'sla_days': 2,
                'api_endpoint_simulated': '/api/v1/interop/uidai/'
            },
            {
                'name': 'Education Department',
                'code': 'EDUCATION',
                'ministry': 'Ministry of Education & National Scholarship Portal',
                'description': 'Student welfare schemes, state & national scholarships, and academic certificate verification via Academic Bank of Credits.',
                'icon': 'fa-graduation-cap',
                'badge_color': '#0d6efd',
                'sla_days': 5,
                'api_endpoint_simulated': '/api/v1/interop/abc-edu/'
            },
            {
                'name': 'Transport Department (Parivahan)',
                'code': 'TRANSPORT',
                'ministry': 'Ministry of Road Transport and Highways',
                'description': 'Citizen driving licenses, learner permits, vehicle registrations, and road transport fitness clearances.',
                'icon': 'fa-car-side',
                'badge_color': '#137a47',
                'sla_days': 4,
                'api_endpoint_simulated': '/api/v1/interop/parivahan/'
            },
            {
                'name': 'Revenue Department',
                'code': 'REVENUE',
                'ministry': 'Department of Revenue & Land Administration',
                'description': 'Issuance of statutory Income Certificates, Residence / Domicile Certificates, and revenue property clearances.',
                'icon': 'fa-coins',
                'badge_color': '#e06d10',
                'sla_days': 7,
                'api_endpoint_simulated': '/api/v1/interop/revenue/'
            },
            {
                'name': 'Health & Family Welfare (ABHA)',
                'code': 'HEALTH',
                'ministry': 'Ministry of Health and Family Welfare (Ayushman Bharat)',
                'description': 'Ayushman Bharat PM-JAY registration, digital ABHA health IDs, and specialized medical benefit disbursements.',
                'icon': 'fa-heart-pulse',
                'badge_color': '#c5221f',
                'sla_days': 3,
                'api_endpoint_simulated': '/api/v1/interop/abdm-health/'
            },
        ]

        created_depts = {}
        for d_data in departments_data:
            dept, _ = Department.objects.update_or_create(
                code=d_data['code'],
                defaults=d_data
            )
            created_depts[d_data['code']] = dept
            self.stdout.write(f"  [+] Department: {dept.name}")

        # 2. Create Government Services
        services_data = [
            # Identity Services
            {
                'department': created_depts['IDENTITY'],
                'name': 'Aadhaar Demographic Update',
                'code': 'ID_AADHAAR_UPDATE',
                'short_description': 'Update name, residential address, or date of birth with verified documentary proof.',
                'full_description': 'Request demographic data corrections in the central Aadhaar registry. Profile information is matched with existing records to verify change eligibility.',
                'eligibility_criteria': 'All citizens holding a 12-digit Aadhaar number with an active linked mobile phone.',
                'processing_fee': 50.00,
                'sla_days': 2,
                'icon': 'fa-address-card',
                'required_document_types': ['Aadhaar Card'],
                'form_config': [
                    {'name': 'update_category', 'label': 'Demographic Field to Update', 'type': 'select', 'options': ['Address', 'Name Spelling', 'Date of Birth', 'Gender'], 'required': True},
                    {'name': 'new_value', 'label': 'Proposed Correct Value', 'type': 'text', 'placeholder': 'Enter correct demographic value', 'required': True},
                    {'name': 'update_justification', 'label': 'Reason for Modification', 'type': 'text', 'placeholder': 'Reason for update', 'required': False},
                ]
            },
            {
                'department': created_depts['IDENTITY'],
                'name': 'Identity Verification Status & DigiLocker Link',
                'code': 'ID_VERIFICATION_STATUS',
                'short_description': 'Verify sovereign digital ID status and cross-link credentials into OneGov Vault.',
                'full_description': 'Performs an instant simulated cryptographic authentication against UIDAI central database and binds digital identity attributes to your citizen profile.',
                'eligibility_criteria': 'Open to all Indian residents.',
                'processing_fee': 0.00,
                'sla_days': 1,
                'icon': 'fa-shield-halved',
                'required_document_types': ['Aadhaar Card'],
                'form_config': [
                    {'name': 'verification_purpose', 'label': 'Verification Purpose', 'type': 'select', 'options': ['Government Benefits Onboarding', 'Bank KYC Interoperability', 'Academic Enrollment', 'General Civic Records'], 'required': True},
                    {'name': 'consent_declaration', 'label': 'Explicit Citizen Consent', 'type': 'select', 'options': ['I provide consent to fetch DigiLocker verified attributes'], 'required': True},
                ]
            },

            # Education Department
            {
                'department': created_depts['EDUCATION'],
                'name': 'Post-Matric Merit-cum-Means Scholarship',
                'code': 'EDU_SCHOLARSHIP',
                'short_description': 'Financial assistance for meritorious students from economically weaker sections.',
                'full_description': 'Annual grant of up to ₹50,000 for students pursuing polytechnic, undergraduate, or postgraduate degree programs. Seamlessly verifies family income via the Revenue Department without asking for duplicate paper certificates.',
                'eligibility_criteria': 'Family annual income must not exceed ₹2,50,000. Minimum 60% aggregate marks in previous qualifying examination.',
                'processing_fee': 0.00,
                'sla_days': 5,
                'icon': 'fa-award',
                'required_document_types': ['Aadhaar Card', 'Income Certificate', 'Educational Marksheet'],
                'form_config': [
                    {'name': 'institution_name', 'label': 'College / Institute Name', 'type': 'text', 'placeholder': 'e.g. Delhi Technological University / IIT Delhi', 'required': True},
                    {'name': 'course_name', 'label': 'Course / Degree Program', 'type': 'text', 'placeholder': 'e.g. B.Tech Computer Science / B.Sc Physics', 'required': True},
                    {'name': 'roll_number', 'label': 'Student Roll / Enrollment No.', 'type': 'text', 'placeholder': 'e.g. 2024/CS/1089', 'required': True},
                    {'name': 'previous_year_percentage', 'label': 'Previous Academic Score (%)', 'type': 'number', 'placeholder': 'e.g. 84.5', 'required': True},
                ]
            },
            {
                'department': created_depts['EDUCATION'],
                'name': 'Higher Education Certificate Verification',
                'code': 'EDU_DEGREE_CERT',
                'short_description': 'Request official attested transcript or degree certificate verification.',
                'full_description': 'Connects to university registers and the Academic Bank of Credits (ABC) to issue authenticated digital degree credentials.',
                'eligibility_criteria': 'Candidates who have completed secondary, senior secondary, diploma, or higher education degrees.',
                'processing_fee': 100.00,
                'sla_days': 4,
                'icon': 'fa-certificate',
                'required_document_types': ['Educational Marksheet', 'Aadhaar Card'],
                'form_config': [
                    {'name': 'university_name', 'label': 'University / Board Board Name', 'type': 'text', 'placeholder': 'e.g. University of Delhi / CBSE', 'required': True},
                    {'name': 'degree_title', 'label': 'Degree / Certificate Title', 'type': 'text', 'placeholder': 'e.g. Bachelor of Science in Information Technology', 'required': True},
                    {'name': 'passing_year', 'label': 'Year of Passing', 'type': 'number', 'placeholder': 'e.g. 2023', 'required': True},
                ]
            },

            # Transport Department
            {
                'department': created_depts['TRANSPORT'],
                'name': 'Driving Licence (Learner / Permanent)',
                'code': 'TRN_DRIVING_LICENCE',
                'short_description': 'Apply for a new driving license or transition from learner to permanent license.',
                'full_description': 'Unified Sarathi-linked application workflow. Reuses citizen address and photograph automatically from central identity vault.',
                'eligibility_criteria': 'Minimum 18 years of age (16 for gearless two-wheelers up to 50cc). Must possess a valid Learner Permit or apply fresh.',
                'processing_fee': 200.00,
                'sla_days': 4,
                'icon': 'fa-id-badge',
                'required_document_types': ['Aadhaar Card', 'Residence Certificate'],
                'form_config': [
                    {'name': 'vehicle_class', 'label': 'Vehicle Category Applied For', 'type': 'select', 'options': ['Motorcycle with Gear (MCWG)', 'Light Motor Vehicle (LMV - Car)', 'Both MCWG & LMV', 'Transport / Heavy Vehicle'], 'required': True},
                    {'name': 'blood_group', 'label': 'Blood Group', 'type': 'select', 'options': ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-'], 'required': True},
                    {'name': 'learner_license_number', 'label': 'Existing Learner Licence No. (if any)', 'type': 'text', 'placeholder': 'e.g. DL-04-2024-001239', 'required': False},
                ]
            },
            {
                'department': created_depts['TRANSPORT'],
                'name': 'Vehicle Registration & Fitness Permit',
                'code': 'TRN_VEHICLE_REG',
                'short_description': 'Issue new commercial/private vehicle registration certificate or road fitness.',
                'full_description': 'Integrated Vahan system portal for road fitness renewal, NOC transfers, and registration certificate issuance.',
                'eligibility_criteria': 'Vehicle owner with valid proof of purchase and active insurance coverage.',
                'processing_fee': 350.00,
                'sla_days': 5,
                'icon': 'fa-truck-front',
                'required_document_types': ['Aadhaar Card', 'Residence Certificate'],
                'form_config': [
                    {'name': 'chassis_number', 'label': 'Vehicle Chassis Number', 'type': 'text', 'placeholder': 'e.g. MA3EW21SC8829101', 'required': True},
                    {'name': 'engine_number', 'label': 'Engine Number', 'type': 'text', 'placeholder': 'e.g. K12M8291028', 'required': True},
                    {'name': 'vehicle_model', 'label': 'Vehicle Make & Model', 'type': 'text', 'placeholder': 'e.g. Maruti Suzuki Swift VXI', 'required': True},
                ]
            },

            # Revenue Department
            {
                'department': created_depts['REVENUE'],
                'name': 'Annual Income Certificate',
                'code': 'REV_INCOME_CERT',
                'short_description': 'Statutory proof of annual family income issued by Sub-Divisional Magistrate.',
                'full_description': 'Essential legal document required for admissions, fee concessions, and government welfare programs. Once approved, the verified income is automatically saved in your OneGov profile and shared with Education & Health departments.',
                'eligibility_criteria': 'Residents of the state with verifiable local occupation and family income declarations.',
                'processing_fee': 20.00,
                'sla_days': 7,
                'icon': 'fa-file-invoice-dollar',
                'required_document_types': ['Aadhaar Card', 'Residence Certificate'],
                'form_config': [
                    {'name': 'certified_income', 'label': 'Declared Total Annual Family Income (INR)', 'type': 'number', 'placeholder': 'e.g. 180000', 'required': True},
                    {'name': 'income_source', 'label': 'Primary Source of Livelihood', 'type': 'select', 'options': ['Agriculture / Farming', 'Private Employment / Salary', 'Small Business / Shopkeeping', 'Government Pension', 'Daily Wage Labor'], 'required': True},
                    {'name': 'employer_or_trade_name', 'label': 'Employer / Business Name', 'type': 'text', 'placeholder': 'e.g. Self-employed or firm name', 'required': False},
                ]
            },
            {
                'department': created_depts['REVENUE'],
                'name': 'Permanent Residence / Domicile Certificate',
                'code': 'REV_RESIDENCE_CERT',
                'short_description': 'Official certificate certifying continuous residence in the state or UT.',
                'full_description': 'Certifies domicile status for state-quota university admissions, public employment recruitment, and state-specific welfare entitlements.',
                'eligibility_criteria': 'Continuous residence in the territory for not less than 3 consecutive years.',
                'processing_fee': 30.00,
                'sla_days': 6,
                'icon': 'fa-house-user',
                'required_document_types': ['Aadhaar Card', 'Educational Marksheet'],
                'form_config': [
                    {'name': 'years_of_residence', 'label': 'Years of Continuous Residence', 'type': 'number', 'placeholder': 'e.g. 15', 'required': True},
                    {'name': 'tehsil_area', 'label': 'Tehsil / Taluka Area', 'type': 'text', 'placeholder': 'e.g. Vasant Vihar / South Delhi', 'required': True},
                    {'name': 'voter_id_number', 'label': 'Electors Photo Identity Card (EPIC) No.', 'type': 'text', 'placeholder': 'e.g. DL/04/012/998124', 'required': False},
                ]
            },

            # Health Department
            {
                'department': created_depts['HEALTH'],
                'name': 'Ayushman Bharat PM-JAY Scheme Registration',
                'code': 'HLT_AYUSHMAN_REG',
                'short_description': 'Free annual health coverage up to ₹5,00,000 per family for secondary & tertiary care.',
                'full_description': 'Direct registration into the National Health Authority database. Reuses verified income data from Revenue Department to instantly validate eligibility without paper trails.',
                'eligibility_criteria': 'Eligible families under SECC / EWS criteria with annual income under ₹2,50,000.',
                'processing_fee': 0.00,
                'sla_days': 3,
                'icon': 'fa-stethoscope',
                'required_document_types': ['Aadhaar Card', 'Income Certificate'],
                'form_config': [
                    {'name': 'family_members_count', 'label': 'Number of Dependent Family Members', 'type': 'number', 'placeholder': 'e.g. 4', 'required': True},
                    {'name': 'ration_card_no', 'label': 'Ration Card Number (NFSA)', 'type': 'text', 'placeholder': 'e.g. RC-982104-DEL', 'required': False},
                    {'name': 'primary_hospital_preference', 'label': 'Preferred Empanelled Hospital', 'type': 'text', 'placeholder': 'e.g. AIIMS New Delhi / Safdarjung Hospital', 'required': False},
                ]
            },
            {
                'department': created_depts['HEALTH'],
                'name': 'Specialized Healthcare Benefit Application',
                'code': 'HLT_HEALTH_BENEFIT',
                'short_description': 'Financial relief for critical illnesses, surgeries, and specialized medical treatments.',
                'full_description': 'Discretionary health welfare grant supporting organ transplants, oncology treatments, and cardiology procedures.',
                'eligibility_criteria': 'Citizens diagnosed with listed critical medical conditions undergoing treatment in empanelled healthcare facilities.',
                'processing_fee': 0.00,
                'sla_days': 4,
                'icon': 'fa-notes-medical',
                'required_document_types': ['Aadhaar Card', 'Health Card'],
                'form_config': [
                    {'name': 'diagnosis_category', 'label': 'Medical Specialty / Diagnosis', 'type': 'select', 'options': ['Cardiology & Heart Surgery', 'Oncology (Cancer Treatment)', 'Nephrology & Renal Dialysis', 'Orthopedic Reconstruction', 'Neurology Intervention'], 'required': True},
                    {'name': 'treatment_hospital_name', 'label': 'Treating Hospital & City', 'type': 'text', 'placeholder': 'e.g. Max Super Speciality Hospital, New Delhi', 'required': True},
                    {'name': 'estimated_medical_cost', 'label': 'Estimated Total Treatment Cost (INR)', 'type': 'number', 'placeholder': 'e.g. 150000', 'required': True},
                ]
            },
        ]

        for s_data in services_data:
            svc, _ = GovernmentService.objects.update_or_create(
                code=s_data['code'],
                defaults=s_data
            )
            self.stdout.write(f"    [*] Service: {svc.name}")

        # 3. Create Admin User
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@onegov.gov.in',
                'first_name': 'Nodal',
                'last_name': 'Administrator',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('admin123')
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.save()

        admin_profile = admin_user.citizen_profile
        admin_profile.role = 'ADMIN'
        admin_profile.full_name = 'Nodal Officer (Central Command)'
        admin_profile.phone_number = '+91 98765 43210'
        admin_profile.state = 'National Capital Territory of Delhi'
        admin_profile.save()
        self.stdout.write(self.style.SUCCESS("  [+] Admin user initialized: admin / admin123"))

        # 4. Create Demo Citizen User
        citizen_user, created = User.objects.get_or_create(
            username='citizen',
            defaults={
                'email': 'aarav.sharma@example.com',
                'first_name': 'Aarav',
                'last_name': 'Sharma',
            }
        )
        citizen_user.set_password('citizen123')
        citizen_user.save()

        c_profile = citizen_user.citizen_profile
        c_profile.role = 'CITIZEN'
        c_profile.full_name = 'Aarav Sharma'
        c_profile.aadhaar_number = '982144321120'
        c_profile.phone_number = '+91 98112 34567'
        c_profile.date_of_birth = datetime.date(2003, 8, 14)
        c_profile.gender = 'Male'
        c_profile.father_or_spouse_name = 'Ramesh Kumar Sharma'
        c_profile.address_line = 'Flat 402, Block B, Pragati Vihar, Near CGO Complex'
        c_profile.district = 'South Delhi'
        c_profile.state = 'National Capital Territory of Delhi'
        c_profile.pincode = '110003'
        c_profile.annual_income = 180000.00
        c_profile.category = 'General'
        c_profile.education_level = 'Undergraduate'
        c_profile.occupation = 'Student / Scholar'
        c_profile.institution_or_employer = 'Delhi Technological University (DTU)'
        c_profile.digilocker_linked = True
        c_profile.save()
        self.stdout.write(self.style.SUCCESS("  [+] Citizen demo user initialized: citizen / citizen123"))

        # 5. Seed Pre-Uploaded Reusable Documents for Citizen
        dummy_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>\nendobj\n4 0 obj\n<< /Length 55 >>\nstream\nBT /F1 18 Tf 50 700 Td (OneGov Verified Document) Tj ET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000117 00000 n \n0000000201 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n308\n%%EOF"

        seed_docs = [
            {
                'citizen': citizen_user,
                'document_type': 'Aadhaar Card',
                'title': 'Aadhaar e-Card (DigiLocker Verified)',
                'document_number': '9821-4432-1120',
                'issued_by': 'Unique Identification Authority of India (UIDAI)',
                'issue_date': datetime.date(2021, 5, 20),
                'filename': 'aadhaar_card_aarav.pdf',
                'reuse_count': 3,
            },
            {
                'citizen': citizen_user,
                'document_type': 'Income Certificate',
                'title': 'Revenue Tehsildar Income Certificate 2024-25',
                'document_number': 'REV/DEL/2024/99120',
                'issued_by': 'Executive Magistrate / Tehsildar South Delhi',
                'issue_date': datetime.date(2024, 4, 15),
                'filename': 'income_certificate_2024.pdf',
                'reuse_count': 2,
            },
            {
                'citizen': citizen_user,
                'document_type': 'Residence Certificate',
                'title': 'Permanent Domicile & Residence Certificate',
                'document_number': 'DOM/2023/DEL/4401',
                'issued_by': 'Sub-Divisional Magistrate (SDM), GNCTD',
                'issue_date': datetime.date(2023, 7, 10),
                'filename': 'residence_domicile.pdf',
                'reuse_count': 2,
            },
            {
                'citizen': citizen_user,
                'document_type': 'Educational Marksheet',
                'title': 'Senior Secondary (12th Class) CBSE Passing Marksheet',
                'document_number': 'CBSE/2021/ROLL/918239',
                'issued_by': 'Central Board of Secondary Education',
                'issue_date': datetime.date(2021, 7, 30),
                'filename': 'cbse_12th_marksheet.pdf',
                'reuse_count': 1,
            },
        ]

        created_docs = []
        for d_info in seed_docs:
            doc = Document.objects.filter(citizen=citizen_user, document_type=d_info['document_type']).first()
            if not doc:
                doc = Document(
                    citizen=citizen_user,
                    document_type=d_info['document_type'],
                    title=d_info['title'],
                    document_number=d_info['document_number'],
                    issued_by=d_info['issued_by'],
                    issue_date=d_info['issue_date'],
                    is_reusable=True,
                    reuse_count=d_info['reuse_count'],
                    is_verified=True,
                )
                doc.file.save(d_info['filename'], ContentFile(dummy_content), save=True)
                self.stdout.write(f"  [+] Seeded reusable document: {doc.title}")
            created_docs.append(doc)

        # 6. Seed Sample Initial Applications to showcase live interoperability & tracking
        if not Application.objects.exists():
            # Application 1: Approved Income Certificate
            app1 = Application.objects.create(
                application_id='OG-2026-REV-88410',
                citizen=citizen_user,
                department=created_depts['REVENUE'],
                service=GovernmentService.objects.get(code='REV_INCOME_CERT'),
                status='APPROVED',
                reused_fields_count=8,
                applicant_data={
                    'common_demographics': {
                        'full_name': 'Aarav Sharma',
                        'aadhaar_number': '982144321120',
                        'phone_number': '+91 98112 34567',
                        'annual_income': '180000.00',
                        'address_line': 'Flat 402, Block B, Pragati Vihar',
                        'district': 'South Delhi',
                        'pincode': '110003',
                    },
                    'service_specific': {
                        'certified_income': '180000',
                        'income_source': 'Private Employment / Salary',
                        'employer_or_trade_name': 'Freelance Software & Tutoring',
                    }
                },
                admin_remarks='Income verification completed by Revenue Circle Officer. Annual family income certified at INR 1,80,000.',
                reviewed_by=admin_user,
                reviewed_at=timezone.now() - datetime.timedelta(days=2)
            )
            app1.documents.add(created_docs[0], created_docs[2])

            ApplicationStatusHistory.objects.create(
                application=app1,
                status='SUBMITTED',
                stage_title='Application Submitted via Single Gateway',
                remarks='Application OG-2026-REV-88410 received. 8 citizen parameters retrieved from Central Registry.',
                updated_by=citizen_user
            )
            ApplicationStatusHistory.objects.create(
                application=app1,
                status='UNDER_REVIEW',
                stage_title='Revenue Inspector Field Inquiry',
                remarks='Physical area verification and local patwari inquiry in progress.',
                updated_by=admin_user
            )
            ApplicationStatusHistory.objects.create(
                application=app1,
                status='APPROVED',
                stage_title='Certificate Dispatched & Verified Hash Generated',
                remarks='Signed by Sub-Divisional Magistrate. Verified income broadcasted to national citizen profile.',
                updated_by=admin_user
            )

            # Application 2: Under Review Scholarship Application
            app2 = Application.objects.create(
                application_id='OG-2026-EDU-88412',
                citizen=citizen_user,
                department=created_depts['EDUCATION'],
                service=GovernmentService.objects.get(code='EDU_SCHOLARSHIP'),
                status='UNDER_REVIEW',
                reused_fields_count=10,
                applicant_data={
                    'common_demographics': {
                        'full_name': 'Aarav Sharma',
                        'aadhaar_number': '982144321120',
                        'phone_number': '+91 98112 34567',
                        'annual_income': '180000.00',
                        'category': 'General',
                        'education_level': 'Undergraduate',
                        'institution_or_employer': 'Delhi Technological University (DTU)',
                    },
                    'service_specific': {
                        'institution_name': 'Delhi Technological University (DTU)',
                        'course_name': 'B.Tech Computer Science & Engineering',
                        'roll_number': '2024/CS/1089',
                        'previous_year_percentage': '88.4',
                    }
                },
                admin_remarks='Institutional bonafide under verification with University Academic Registry.',
                reviewed_by=admin_user,
                reviewed_at=timezone.now() - datetime.timedelta(hours=6)
            )
            app2.documents.add(created_docs[0], created_docs[1], created_docs[3])

            ApplicationStatusHistory.objects.create(
                application=app2,
                status='SUBMITTED',
                stage_title='Application Submitted via National Scholarship Gateway',
                remarks='Auto-retrieved verified income (INR 1,80,000) directly from Revenue Department without paper resubmission.',
                updated_by=citizen_user
            )
            ApplicationStatusHistory.objects.create(
                application=app2,
                status='UNDER_REVIEW',
                stage_title='Merit Evaluation & University Registry Interop',
                remarks='Awaiting formal verification from DTU registrar.',
                updated_by=admin_user
            )

            # Seed Telemetry Interoperability Logs
            InteroperabilityLog.objects.create(
                application=app2,
                source_department='Revenue Department',
                target_department='Education Department',
                action_type='INCOME_VERIFY',
                status='SUCCESS',
                latency_ms=92,
                details='Citizen Aarav Sharma certified income (₹1,80,000) verified via Revenue SDM database without requiring duplicate submission.'
            )
            InteroperabilityLog.objects.create(
                application=app2,
                source_department='DigiLocker Central Vault',
                target_department='Education Department',
                action_type='DIGILOCKER_PULL',
                status='SUCCESS',
                latency_ms=138,
                details='Cryptographically pulled verified CBSE 12th Marksheet and Aadhaar card.'
            )
            InteroperabilityLog.objects.create(
                application=app1,
                source_department='Identity Services (UIDAI)',
                target_department='Revenue Department',
                action_type='IDENTITY_AUTH',
                status='SUCCESS',
                latency_ms=68,
                details='Demographics and biometric token authenticated via UIDAI Gateway.'
            )

            self.stdout.write(self.style.SUCCESS("  [+] Sample applications & interoperability logs created!"))

        self.stdout.write(self.style.SUCCESS("Successfully seeded OneGov database! Ready for hackathon demo."))
