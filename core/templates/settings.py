TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'core/templates'],  # Ensure this line exists
        'APP_DIRS': True,
        ...
    },
]

