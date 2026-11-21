from django.db import migrations, models

def create_initial_data(apps, schema_editor):
    Department = apps.get_model('departments', 'Department')
    GovernmentService = apps.get_model('departments', 'GovernmentService')

    # Create Departments if they don't exist
    education_dep, _ = Department.objects.get_or_create(
        code='EDUCATION',
        defaults={
            'name': 'Education Department',
            'description': 'Handles education-related services and scholarships.',
            'icon': 'fa-graduation-cap',
            'badge_color': '#0055AA',
        },
    )
    revenue_dep, _ = Department.objects.get_or_create(
        code='REVENUE',
        defaults={
            'name': 'Revenue Department',
            'description': 'Manages revenue services such as income certificates.',
            'icon': 'fa-money-bill-wave',
            'badge_color': '#006600',
        },
    )

    # Scholarship service
    GovernmentService.objects.get_or_create(
        code='EDU_SCHOLARSHIP',
        defaults={
            'department': education_dep,
            'name': 'Post-Matric Scholarship',
            'short_description': 'Scholarship for post‑matric students.',
            'full_description': 'Provides financial assistance for higher education based on merit and means.',
            'required_document_types': ['Aadhaar Card', 'Educational Marksheet'],
            'form_config': [
                {
                    'name': 'institution_name',
                    'label': 'Institution Name',
                    'type': 'text',
                    'required': True,
                },
                {
                    'name': 'course_name',
                    'label': 'Course Name',
                    'type': 'text',
                    'required': True,
                },
                {
                    'name': 'roll_number',
                    'label': 'Roll Number',
                    'type': 'text',
                    'required': True,
                },
                {
                    'name': 'previous_year_percentage',
                    'label': 'Prev. Year %',
                    'type': 'number',
                    'required': True,
                },
            ],
        },
    )

    # Income certificate service
    GovernmentService.objects.get_or_create(
        code='REV_INCOME_CERT',
        defaults={
            'department': revenue_dep,
            'name': 'Income Certificate',
            'short_description': 'Official certificate of declared income.',
            'full_description': 'Generates an income certificate for tax and academic purposes.',
            'required_document_types': ['Aadhaar Card', 'Income Certificate'],
            'form_config': [
                {
                    'name': 'certified_income',
                    'label': 'Certified Income',
                    'type': 'number',
                    'required': True,
                },
                {
                    'name': 'income_source',
                    'label': 'Income Source',
                    'type': 'text',
                    'required': True,
                },
                {
                    'name': 'employer_or_trade_name',
                    'label': 'Employer / Trade Name',
                    'type': 'text',
                    'required': True,
                },
            ],
        },
    )

def remove_initial_data(apps, schema_editor):
    Department = apps.get_model('departments', 'Department')
    GovernmentService = apps.get_model('departments', 'GovernmentService')
    GovernmentService.objects.filter(code__in=['EDU_SCHOLARSHIP', 'REV_INCOME_CERT']).delete()
    Department.objects.filter(code__in=['EDUCATION', 'REVENUE']).delete()

class Migration(migrations.Migration):
    dependencies = [
        ('departments', '0001_initial'),
    ]
    operations = [
        migrations.RunPython(create_initial_data, reverse_code=remove_initial_data),
    ]
