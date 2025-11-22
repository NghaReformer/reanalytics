#!/usr/bin/env python
"""
Generate Postman Collection from OpenAPI Schema

This script converts the OpenAPI 3.0 schema to a Postman Collection v2.1 format.

Usage:
    python scripts/generate_postman_collection.py
    python scripts/generate_postman_collection.py --schema openapi-schema.json --output postman.json
    python scripts/generate_postman_collection.py --base-url https://api.example.com
"""

import os
import sys
import json
import argparse
from pathlib import Path
from urllib.parse import urljoin
from typing import Dict, List, Any

# Add Django project to path
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from drf_spectacular.generators import SchemaGenerator


class PostmanCollectionGenerator:
    """Convert OpenAPI schema to Postman Collection v2.1"""

    def __init__(self, schema: Dict[str, Any], base_url: str = 'http://localhost:8000'):
        self.schema = schema
        self.base_url = base_url
        self.collection = {
            'info': {
                'name': schema.get('info', {}).get('title', 'API Collection'),
                'description': schema.get('info', {}).get('description', ''),
                'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
                '_postman_id': '',
                'version': schema.get('info', {}).get('version', '1.0.0'),
            },
            'item': [],
            'auth': {
                'type': 'bearer',
                'bearer': [
                    {
                        'key': 'token',
                        'value': '{{access_token}}',
                        'type': 'string'
                    }
                ]
            },
            'variable': [
                {
                    'key': 'base_url',
                    'value': base_url,
                    'type': 'string'
                },
                {
                    'key': 'access_token',
                    'value': '',
                    'type': 'string'
                },
                {
                    'key': 'refresh_token',
                    'value': '',
                    'type': 'string'
                }
            ]
        }

    def generate(self) -> Dict[str, Any]:
        """Generate the Postman collection"""
        paths = self.schema.get('paths', {})

        # Group endpoints by tags
        grouped_endpoints = {}

        for path, methods in paths.items():
            for method, operation in methods.items():
                if method.upper() not in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']:
                    continue

                tags = operation.get('tags', ['Uncategorized'])
                tag = tags[0] if tags else 'Uncategorized'

                if tag not in grouped_endpoints:
                    grouped_endpoints[tag] = []

                grouped_endpoints[tag].append({
                    'path': path,
                    'method': method.upper(),
                    'operation': operation
                })

        # Create folder for each tag
        for tag, endpoints in sorted(grouped_endpoints.items()):
            folder = {
                'name': tag,
                'item': []
            }

            for endpoint in endpoints:
                request_item = self._create_request_item(
                    endpoint['path'],
                    endpoint['method'],
                    endpoint['operation']
                )
                folder['item'].append(request_item)

            self.collection['item'].append(folder)

        return self.collection

    def _create_request_item(self, path: str, method: str, operation: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Postman request item"""
        item = {
            'name': operation.get('summary', path),
            'request': {
                'method': method,
                'header': [],
                'url': {
                    'raw': f'{{{{base_url}}}}{path}',
                    'host': ['{{base_url}}'],
                    'path': path.strip('/').split('/'),
                    'query': []
                },
                'description': operation.get('description', '')
            },
            'response': []
        }

        # Add authentication if required
        security = operation.get('security', self.schema.get('security', []))
        if security:
            item['request']['auth'] = {
                'type': 'bearer',
                'bearer': [
                    {
                        'key': 'token',
                        'value': '{{access_token}}',
                        'type': 'string'
                    }
                ]
            }

        # Add headers
        item['request']['header'].append({
            'key': 'Content-Type',
            'value': 'application/json',
            'type': 'text'
        })

        # Add query parameters
        parameters = operation.get('parameters', [])
        for param in parameters:
            if param.get('in') == 'query':
                item['request']['url']['query'].append({
                    'key': param['name'],
                    'value': '',
                    'description': param.get('description', ''),
                    'disabled': not param.get('required', False)
                })

        # Add request body if present
        request_body = operation.get('requestBody')
        if request_body:
            content = request_body.get('content', {})
            if 'application/json' in content:
                schema = content['application/json'].get('schema', {})
                example_body = self._generate_example_from_schema(schema)

                item['request']['body'] = {
                    'mode': 'raw',
                    'raw': json.dumps(example_body, indent=2),
                    'options': {
                        'raw': {
                            'language': 'json'
                        }
                    }
                }

        return item

    def _generate_example_from_schema(self, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate example data from schema"""
        # Check for example in schema
        if 'example' in schema:
            return schema['example']

        # Check for examples in schema
        if 'examples' in schema and schema['examples']:
            first_example = list(schema['examples'].values())[0]
            if 'value' in first_example:
                return first_example['value']

        # Generate from properties
        if 'properties' in schema:
            example = {}
            for prop_name, prop_schema in schema['properties'].items():
                if 'example' in prop_schema:
                    example[prop_name] = prop_schema['example']
                elif prop_schema.get('type') == 'string':
                    example[prop_name] = f'<{prop_name}>'
                elif prop_schema.get('type') == 'integer':
                    example[prop_name] = 0
                elif prop_schema.get('type') == 'number':
                    example[prop_name] = 0.0
                elif prop_schema.get('type') == 'boolean':
                    example[prop_name] = False
                elif prop_schema.get('type') == 'array':
                    example[prop_name] = []
                elif prop_schema.get('type') == 'object':
                    example[prop_name] = {}
            return example

        return {}


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Generate Postman Collection from OpenAPI Schema'
    )
    parser.add_argument(
        '--schema',
        type=str,
        help='Path to OpenAPI schema JSON file (if not provided, generates from API)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='postman_collection.json',
        help='Output file path (default: postman_collection.json)'
    )
    parser.add_argument(
        '--base-url',
        type=str,
        default='http://localhost:8000',
        help='Base URL for API requests (default: http://localhost:8000)'
    )

    args = parser.parse_args()

    print('Generating Postman Collection...')

    # Load or generate schema
    if args.schema:
        print(f'Loading schema from {args.schema}...')
        with open(args.schema, 'r') as f:
            schema = json.load(f)
    else:
        print('Generating schema from Django API...')
        generator = SchemaGenerator(
            title='ReAnalytics & Consulting API',
            description='Multi-level referral system with subscription management',
            version='1.0.0',
        )
        schema = generator.get_schema(request=None, public=True)

    # Generate Postman collection
    postman_generator = PostmanCollectionGenerator(schema, args.base_url)
    collection = postman_generator.generate()

    # Write to file
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(collection, f, indent=2, ensure_ascii=False)

    file_size = output_path.stat().st_size / 1024

    print(f'\n Postman Collection generated successfully!')
    print(f'  File: {args.output}')
    print(f'  Size: {file_size:.2f} KB')
    print(f'  Folders: {len(collection["item"])}')

    total_requests = sum(len(folder['item']) for folder in collection['item'])
    print(f'  Requests: {total_requests}')

    print(f'\nImport into Postman:')
    print(f'  1. Open Postman')
    print(f'  2. Click "Import" button')
    print(f'  3. Select "{args.output}"')
    print(f'  4. Configure variables:')
    print(f'     - base_url: {args.base_url}')
    print(f'     - access_token: <your JWT token>')


if __name__ == '__main__':
    main()
