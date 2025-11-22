"""
Management command to generate OpenAPI schema file

Usage:
    python manage.py generate_api_schema
    python manage.py generate_api_schema --format yaml
    python manage.py generate_api_schema --output schema.json
"""

import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.validation import validate_schema


class Command(BaseCommand):
    help = 'Generate OpenAPI schema file for API documentation'

    def add_arguments(self, parser):
        parser.add_argument(
            '--format',
            type=str,
            default='json',
            choices=['json', 'yaml'],
            help='Output format (json or yaml, default: json)'
        )
        parser.add_argument(
            '--output',
            type=str,
            default='openapi-schema.json',
            help='Output file path (default: openapi-schema.json)'
        )
        parser.add_argument(
            '--validate',
            action='store_true',
            help='Validate schema before writing'
        )
        parser.add_argument(
            '--indent',
            type=int,
            default=2,
            help='JSON indentation level (default: 2)'
        )
        parser.add_argument(
            '--minify',
            action='store_true',
            help='Minify JSON output (no indentation)'
        )

    def handle(self, *args, **options):
        format_type = options['format']
        output_file = options['output']
        validate = options['validate']
        indent = None if options['minify'] else options['indent']

        self.stdout.write(self.style.NOTICE('Generating OpenAPI schema...'))

        try:
            # Generate schema
            generator = SchemaGenerator(
                title='ReAnalytics & Consulting API',
                description='Multi-level referral system with subscription management',
                version='1.0.0',
            )
            schema = generator.get_schema(request=None, public=True)

            # Validate if requested
            if validate:
                self.stdout.write(self.style.NOTICE('Validating schema...'))
                try:
                    validate_schema(schema)
                    self.stdout.write(self.style.SUCCESS('Schema validation passed!'))
                except Exception as e:
                    raise CommandError(f'Schema validation failed: {str(e)}')

            # Ensure output directory exists
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Write schema file
            if format_type == 'json':
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(schema, f, indent=indent, ensure_ascii=False)
            else:  # yaml
                try:
                    import yaml
                    with open(output_file, 'w', encoding='utf-8') as f:
                        yaml.dump(schema, f, default_flow_style=False, allow_unicode=True)
                except ImportError:
                    raise CommandError(
                        'PyYAML is required for YAML output. '
                        'Install it with: pip install pyyaml'
                    )

            # Get file size
            file_size = output_path.stat().st_size
            file_size_kb = file_size / 1024

            self.stdout.write(
                self.style.SUCCESS(
                    f'\nSchema successfully generated!\n'
                    f'Format: {format_type.upper()}\n'
                    f'File: {output_file}\n'
                    f'Size: {file_size_kb:.2f} KB\n'
                )
            )

            # Display statistics
            endpoints_count = sum(len(methods) for methods in schema.get('paths', {}).values())
            components_count = len(schema.get('components', {}).get('schemas', {}))

            self.stdout.write(
                self.style.NOTICE(
                    f'\nSchema Statistics:\n'
                    f'- API Paths: {len(schema.get("paths", {}))}\n'
                    f'- HTTP Operations: {endpoints_count}\n'
                    f'- Schema Components: {components_count}\n'
                )
            )

            # Usage instructions
            self.stdout.write(
                self.style.NOTICE(
                    f'\nNext Steps:\n'
                    f'1. Import into Swagger Editor: https://editor.swagger.io/\n'
                    f'2. Generate client SDK: https://github.com/OpenAPITools/openapi-generator\n'
                    f'3. View in Postman: Import as OpenAPI 3.0 spec\n'
                    f'4. Share with frontend team for API integration\n'
                )
            )

        except Exception as e:
            raise CommandError(f'Error generating schema: {str(e)}')
