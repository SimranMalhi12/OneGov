from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from django.urls import reverse
from .models import AdminProfile


class AdminAndSuperAdminFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Valid 1x1 PNG bytes
        self.sample_png = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0'
            b'\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82'
        )

    def _register_admin(self, username='officer_raj', emp_id='GOV-DEL-2026-0412'):
        id_file = SimpleUploadedFile('govt_id.png', self.sample_png, content_type='image/png')
        return self.client.post(reverse('admin_register'), {
            'full_name': 'Rajesh Verma',
            'official_email': 'rajesh.verma@gov.in',
            'phone_number': '9876543210',
            'username': username,
            'employee_id': emp_id,
            'department_name': 'Revenue Department',
            'designation': 'Nodal Officer',
            'id_card_photo': id_file,
            'password': 'Officer@2026',
            'confirm_password': 'Officer@2026',
            'certify': True,
        }, follow=True)

    def test_admin_registration_requires_superadmin_verification(self):
        resp = self._register_admin()
        self.assertEqual(resp.status_code, 200)

        user = User.objects.get(username='officer_raj')
        self.assertFalse(user.is_staff)
        admin_profile = AdminProfile.objects.get(user=user)
        self.assertEqual(admin_profile.verification_status, 'PENDING')

        # Pending admin cannot sign in to Administration Portal
        login_resp = self.client.post(reverse('admin_login'), {
            'username': 'officer_raj',
            'password': 'Officer@2026',
        }, follow=True)
        self.assertEqual(login_resp.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertIn('Pending Verification', login_resp.content.decode('utf-8'))

        # Pending admin also cannot bypass via Citizen Sign In
        citizen_login_resp = self.client.post(reverse('login'), {
            'username': 'officer_raj',
            'password': 'Officer@2026',
        }, follow=True)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_fixed_superadmin_verifies_admin_and_allows_signin(self):
        self._register_admin()
        admin_profile = AdminProfile.objects.get(user__username='officer_raj')

        # Wrong SuperAdmin credentials rejected
        bad_sa = self.client.post(reverse('superadmin_login'), {
            'username': settings.SUPERADMIN_USERNAME,
            'password': 'wrongpassword',
        }, follow=True)
        self.assertNotIn('_auth_user_id', self.client.session)

        # Fixed SuperAdmin credentials succeed
        sa_resp = self.client.post(reverse('superadmin_login'), {
            'username': settings.SUPERADMIN_USERNAME,
            'password': settings.SUPERADMIN_PASSWORD,
        }, follow=True)
        self.assertEqual(sa_resp.status_code, 200)
        self.assertIn('_auth_user_id', self.client.session)

        # SuperAdmin can view ID card
        id_resp = self.client.get(reverse('superadmin_view_id_card', args=[admin_profile.id]))
        self.assertEqual(id_resp.status_code, 200)
        id_resp.close()

        # SuperAdmin verifies the admin
        verify_resp = self.client.post(reverse('superadmin_verify_admin', args=[admin_profile.id]), {
            'action': 'VERIFIED',
            'remarks': 'Verified against NIC roster',
        }, follow=True)
        self.assertEqual(verify_resp.status_code, 200)

        admin_profile.refresh_from_db()
        admin_profile.user.refresh_from_db()
        self.assertEqual(admin_profile.verification_status, 'VERIFIED')
        self.assertTrue(admin_profile.user.is_staff)

        # Log out SuperAdmin, now verified admin can sign in and access Admin Dashboard
        self.client.logout()
        adm_login = self.client.post(reverse('admin_login'), {
            'username': 'officer_raj',
            'password': 'Officer@2026',
        }, follow=True)
        self.assertEqual(adm_login.status_code, 200)
        self.assertIn('_auth_user_id', self.client.session)
        self.assertIn('Administrator Dashboard', adm_login.content.decode('utf-8'))

        # Clean up uploaded test file
        if admin_profile.id_card_photo:
            admin_profile.id_card_photo.delete(save=False)

    def test_superadmin_reject_blocks_admin_signin(self):
        self._register_admin(username='officer_bad', emp_id='GOV-DEL-2026-9999')
        admin_profile = AdminProfile.objects.get(user__username='officer_bad')

        self.client.post(reverse('superadmin_login'), {
            'username': settings.SUPERADMIN_USERNAME,
            'password': settings.SUPERADMIN_PASSWORD,
        })
        self.client.post(reverse('superadmin_verify_admin', args=[admin_profile.id]), {
            'action': 'REJECTED',
            'remarks': 'Unclear ID scan',
        })
        self.client.logout()

        login_resp = self.client.post(reverse('admin_login'), {
            'username': 'officer_bad',
            'password': 'Officer@2026',
        }, follow=True)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertIn('rejected', login_resp.content.decode('utf-8').lower())

        if admin_profile.id_card_photo:
            admin_profile.id_card_photo.delete(save=False)
