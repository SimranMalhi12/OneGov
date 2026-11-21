import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'onegov.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import CitizenProfile
from departments.models import Department, GovernmentService
from documents.models import Document
from applications.models import Application, ApplicationStatusHistory, InteroperabilityLog
from applications.services import InteroperabilityService

def run_tests():
    print("=" * 70)
    print("ONEGOV - END-TO-END AUTOMATED VERIFICATION SUITE")
    print("=" * 70)

    # Clean up any previous test run citizen
    User.objects.filter(username='priya_patel').delete()

    client = Client()

    # STEP 1: Register a citizen
    print("\n[Step 1] Registering a new test citizen 'priya_patel'...")
    reg_data = {
        'username': 'priya_patel',
        'email': 'priya.patel@example.com',
        'password': 'TestPassword@123',
        'confirm_password': 'TestPassword@123',
        'full_name': 'Priya Patel',
        'phone_number': '9876543210',
        'aadhaar_number': '882199432110',
        'role': 'CITIZEN',
    }
    resp = client.post('/register/', reg_data, follow=True)
    assert resp.status_code == 200, f"Registration failed: {resp.status_code}"
    priya_user = User.objects.get(username='priya_patel')
    assert priya_user is not None
    assert priya_user.citizen_profile.role == 'CITIZEN'
    print("  -> Priya Patel registered and logged in successfully.")

    # STEP 2: Log out and Log back in
    print("\n[Step 2] Testing explicit login...")
    client.logout()
    login_resp = client.post('/login/', {
        'username': 'priya_patel',
        'password': 'TestPassword@123'
    }, follow=True)
    assert login_resp.status_code == 200
    print("  -> Authentication successful.")

    # STEP 3: Complete Citizen Profile
    print("\n[Step 3] Completing centralized citizen profile...")
    profile_data = {
        'full_name': 'Priya Patel',
        'phone_number': '9876543210',
        'aadhaar_number': '882199432110',
        'date_of_birth': '2002-11-20',
        'gender': 'Female',
        'father_or_spouse_name': 'Kirit Patel',
        'address_line': 'House 14, Shanti Nagar, Sector 12',
        'district': 'Gandhinagar',
        'state': 'Gujarat',
        'pincode': '382012',
        'annual_income': '150000.00',
        'category': 'OBC',
        'education_level': 'Undergraduate',
        'occupation': 'Engineering Student',
        'institution_or_employer': 'Gujarat Technological University',
    }
    prof_resp = client.post('/profile/', profile_data, follow=True)
    assert prof_resp.status_code == 200
    priya_user.citizen_profile.refresh_from_db()
    assert priya_user.citizen_profile.profile_completion >= 80
    assert priya_user.citizen_profile.annual_income == 150000.00
    print(f"  -> Profile completed ({priya_user.citizen_profile.profile_completion}% complete).")

    # STEP 4: Upload Documents to Reusable Vault
    print("\n[Step 4] Uploading documents to Reusable DigiLocker Vault...")
    pdf_content = b"%PDF-1.4 sample marksheet and income verification document content"
    
    doc1_file = SimpleUploadedFile("marksheet.pdf", pdf_content, content_type="application/pdf")
    doc_resp1 = client.post('/documents/upload/', {
        'document_type': 'Educational Marksheet',
        'title': '12th HSC Marksheet & Passing Certificate',
        'document_number': 'GSEB/2020/99812',
        'issued_by': 'Gujarat Secondary and Higher Secondary Board',
        'issue_date': '2020-06-15',
        'file': doc1_file,
        'is_reusable': True,
    }, follow=True)
    assert doc_resp1.status_code == 200

    doc2_file = SimpleUploadedFile("aadhaar.pdf", pdf_content, content_type="application/pdf")
    doc_resp2 = client.post('/documents/upload/', {
        'document_type': 'Aadhaar Card',
        'title': 'e-Aadhaar Identity Card',
        'document_number': '8821-9943-2110',
        'issued_by': 'UIDAI',
        'issue_date': '2021-01-10',
        'file': doc2_file,
        'is_reusable': True,
    }, follow=True)
    assert doc_resp2.status_code == 200

    doc3_file = SimpleUploadedFile("residence.pdf", pdf_content, content_type="application/pdf")
    doc_resp3 = client.post('/documents/upload/', {
        'document_type': 'Residence Certificate',
        'title': 'Domicile and Residence Certificate',
        'document_number': 'DOM/GUJ/2022/4102',
        'issued_by': 'Mamlatdar Office',
        'issue_date': '2022-03-20',
        'file': doc3_file,
        'is_reusable': True,
    }, follow=True)
    assert doc_resp3.status_code == 200

    priya_docs = Document.objects.filter(citizen=priya_user)
    assert priya_docs.count() == 3
    print(f"  -> {priya_docs.count()} documents successfully uploaded to reusable repository.")

    # STEP 5: Apply for Scholarship (Education Department)
    print("\n[Step 5] Applying for Post-Matric Scholarship (reusing Aadhaar & Marksheet, uploading missing income)...")
    scholarship_svc = GovernmentService.objects.get(code='EDU_SCHOLARSHIP')
    
    matched_doc_ids = [d.id for d in priya_docs.filter(document_type__in=['Aadhaar Card', 'Educational Marksheet'])]
    dummy_income_file = SimpleUploadedFile("income.pdf", pdf_content, content_type="application/pdf")
    
    apply_resp1 = client.post(f'/services/{scholarship_svc.code}/apply/', {
        'institution_name': 'Gujarat Technological University',
        'course_name': 'B.Tech Information Technology',
        'roll_number': '2022/IT/042',
        'previous_year_percentage': '89.2',
        'selected_documents': matched_doc_ids,
        'applicant_declaration_remarks': 'Applying for OBC merit-cum-means scholarship.',
        'upload_income_certificate': dummy_income_file,
    }, follow=True)
    assert apply_resp1.status_code == 200

    scholarship_app = Application.objects.filter(citizen=priya_user, service=scholarship_svc).first()
    assert scholarship_app is not None
    assert scholarship_app.reused_fields_count > 5
    assert scholarship_app.status == 'SUBMITTED'
    print(f"  -> Scholarship application submitted. Application ID: {scholarship_app.application_id}")
    print(f"  -> Profile fields auto-populated: {scholarship_app.reused_fields_count}")

    # STEP 6: Apply for Income Certificate (Revenue Department) using previously stored info
    print("\n[Step 6] Applying for Revenue Department Income Certificate using stored citizen info & documents...")
    income_svc = GovernmentService.objects.get(code='REV_INCOME_CERT')
    all_reusable_docs = [d.id for d in Document.objects.filter(citizen=priya_user)]

    apply_resp2 = client.post(f'/services/{income_svc.code}/apply/', {
        'certified_income': '150000',
        'income_source': 'Private Employment / Salary',
        'employer_or_trade_name': 'Engineering Consultant',
        'selected_documents': all_reusable_docs,
        'applicant_declaration_remarks': 'Income verification for university concession.',
    }, follow=True)
    assert apply_resp2.status_code == 200

    income_app = Application.objects.filter(citizen=priya_user, service=income_svc).first()
    assert income_app is not None
    print(f"  -> Income Certificate application submitted. Application ID: {income_app.application_id}")

    # STEP 7: Track Both Applications
    print("\n[Step 7] Testing application tracking page...")
    track_resp1 = client.get(f'/track/{scholarship_app.application_id}/')
    assert track_resp1.status_code == 200
    assert scholarship_app.application_id in track_resp1.content.decode('utf-8')

    track_resp2 = client.get(f'/track/{income_app.application_id}/')
    assert track_resp2.status_code == 200
    assert income_app.application_id in track_resp2.content.decode('utf-8')
    print("  -> Both applications successfully tracked with timeline histories.")

    
    # STEP 8: Log in as Administrator
    print("\n[Step 8] Logging in as administrator 'admin'...")

    # Ensure admin account exists for automated testing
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

    # Ensure admin profile exists
    admin_profile, _ = CitizenProfile.objects.get_or_create(
        user=admin_user,
        defaults={
            'role': 'ADMIN',
            'full_name': 'Nodal Administrator'
        }
    )

    admin_profile.role = 'ADMIN'
    admin_profile.save()

    # Login as admin
    client.logout()

    admin_login = client.post('/login/', {
        'username': 'admin',
        'password': 'admin123'
    }, follow=True)

    assert admin_login.status_code == 200

    admin_user = User.objects.get(username='admin')
    print("  -> Administrator logged in.")


    # STEP 9: Approve one application and Reject another
    print("\n[Step 9] Scrutinizing applications: Approving scholarship, Rejecting income certificate...")
    # Approve Scholarship
    appr_resp = client.post(f'/applications/{scholarship_app.application_id}/review/', {
        'status': 'APPROVED',
        'admin_remarks': 'Merit score and OBC eligibility verified. Scholarship amount ₹45,000 disbursed.',
        'next': '/admin-portal/dashboard/'
    }, follow=True)
    assert appr_resp.status_code == 200
    scholarship_app.refresh_from_db()
    assert scholarship_app.status == 'APPROVED'
    print(f"  -> Application {scholarship_app.application_id} APPROVED.")

    # Reject Income Certificate with remarks
    rej_resp = client.post(f'/applications/{income_app.application_id}/review/', {
        'status': 'REJECTED',
        'admin_remarks': 'Employer salary slip missing. Please submit latest 3 months salary slip for verification.',
        'next': '/admin-portal/dashboard/'
    }, follow=True)
    assert rej_resp.status_code == 200
    income_app.refresh_from_db()
    assert income_app.status == 'REJECTED'
    print(f"  -> Application {income_app.application_id} REJECTED with remarks.")

    # STEP 10: Verify updated statuses in Citizen Dashboard
    print("\n[Step 10] Verifying updated statuses appear in Citizen Dashboard...")
    client.logout()
    client.post('/login/', {'username': 'priya_patel', 'password': 'TestPassword@123'}, follow=True)
    dash_resp = client.get('/citizen/dashboard/')
    assert dash_resp.status_code == 200
    content = dash_resp.content.decode('utf-8')
    assert 'Approved' in content
    assert 'Rejected' in content
    assert scholarship_app.application_id in content
    assert income_app.application_id in content
    print("  -> Updated statuses (1 Approved, 1 Rejected) successfully verified on Priya Patel's Citizen Dashboard!")

    print("\n" + "=" * 70)
    print("ALL 10 VERIFICATION STEPS PASSED WITH 100% SUCCESS!")
    print("=" * 70)

if __name__ == '__main__':
    run_tests()
