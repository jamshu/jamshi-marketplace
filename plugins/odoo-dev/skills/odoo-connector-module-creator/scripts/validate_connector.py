#!/usr/bin/env python3
"""
Validate Odoo connector module structure and dependencies.

Usage:
    python3 validate_connector.py <connector_module_path>

Example:
    python3 validate_connector.py ~/addons/shopify_connector
"""

import argparse
import sys
from pathlib import Path
import ast


class ConnectorValidator:
    """Validator for Odoo connector modules."""

    def __init__(self, module_path):
        self.module_path = Path(module_path)
        self.errors = []
        self.warnings = []
        self.info = []

    def error(self, message):
        """Add error message."""
        self.errors.append(f"❌ ERROR: {message}")

    def warning(self, message):
        """Add warning message."""
        self.warnings.append(f"⚠️  WARNING: {message}")

    def info_msg(self, message):
        """Add info message."""
        self.info.append(f"ℹ️  INFO: {message}")

    def validate_structure(self):
        """Validate basic directory structure."""
        print("\\n🔍 Validating module structure...")

        required_files = [
            '__manifest__.py',
            '__init__.py',
            'models/__init__.py',
            'security/ir.model.access.csv',
        ]

        for file_path in required_files:
            full_path = self.module_path / file_path
            if not full_path.exists():
                self.error(f"Required file missing: {file_path}")
            else:
                self.info_msg(f"Found: {file_path}")

        recommended_dirs = ['views', 'security', 'models', 'wizards', 'data']
        for dir_name in recommended_dirs:
            dir_path = self.module_path / dir_name
            if not dir_path.exists():
                self.warning(f"Recommended directory missing: {dir_name}/")

    def validate_manifest(self):
        """Validate __manifest__.py."""
        print("\\n🔍 Validating __manifest__.py...")

        manifest_path = self.module_path / '__manifest__.py'
        if not manifest_path.exists():
            return  # Already reported in structure validation

        try:
            with open(manifest_path, 'r') as f:
                content = f.read()
                manifest = ast.literal_eval(content)

            # Check required fields
            required_fields = ['name', 'version', 'depends', 'data']
            for field in required_fields:
                if field not in manifest:
                    self.error(f"__manifest__.py missing required field: {field}")
                else:
                    self.info_msg(f"Found manifest field: {field}")

            # Check dependencies
            if 'depends' in manifest:
                depends = manifest['depends']
                if 'generic_connector' not in depends:
                    self.error("Missing dependency: generic_connector")
                else:
                    self.info_msg("Found dependency: generic_connector")

                if 'queue_job' not in depends:
                    self.warning("Missing recommended dependency: queue_job")
                else:
                    self.info_msg("Found dependency: queue_job")

            # Check version format
            if 'version' in manifest:
                version = manifest['version']
                if not version.startswith('16.0.'):
                    self.warning(f"Version should start with '16.0.' for Odoo 16: {version}")

        except Exception as e:
            self.error(f"Failed to parse __manifest__.py: {str(e)}")

    def validate_models(self):
        """Validate model files."""
        print("\\n🔍 Validating models...")

        models_dir = self.module_path / 'models'
        if not models_dir.exists():
            return

        # Check for backend model
        backend_files = list(models_dir.glob('*backend*.py'))
        if not backend_files:
            self.error("No backend model found (should have a file like 'backend.py')")
        else:
            self.info_msg(f"Found backend model: {backend_files[0].name}")
            self._validate_backend_model(backend_files[0])

        # Check for adapter
        adapter_files = list(models_dir.glob('*adapter*.py'))
        if not adapter_files:
            self.warning("No adapter model found (recommended: 'adapter.py')")
        else:
            self.info_msg(f"Found adapter model: {adapter_files[0].name}")

        # Check for binding models
        binding_files = list(models_dir.glob('*binding*.py'))
        if not binding_files:
            self.warning("No binding models found")
        else:
            self.info_msg(f"Found {len(binding_files)} binding model(s)")

    def _validate_backend_model(self, backend_file):
        """Validate backend model content."""
        try:
            with open(backend_file, 'r') as f:
                content = f.read()

            # Check for inheritance from generic.backend
            if 'generic.backend' not in content:
                self.error("Backend model should inherit from 'generic.backend'")

            # Check for _backend_type
            if '_backend_type' not in content:
                self.warning("Backend model should define '_backend_type'")

            # Check for API configuration fields
            recommended_fields = ['api_url', 'api_key']
            for field in recommended_fields:
                if field not in content:
                    self.warning(f"Backend model missing recommended field: {field}")

        except Exception as e:
            self.error(f"Failed to validate backend model: {str(e)}")

    def validate_security(self):
        """Validate security configuration."""
        print("\\n🔍 Validating security...")

        access_file = self.module_path / 'security' / 'ir.model.access.csv'
        if not access_file.exists():
            return

        try:
            with open(access_file, 'r') as f:
                lines = f.readlines()

            if len(lines) < 2:
                self.warning("Security file seems empty (should have header + access rules)")
                return

            # Check header
            header = lines[0].strip()
            expected_header = 'id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink'
            if header != expected_header:
                self.error("Invalid security file header")

            # Count rules
            num_rules = len(lines) - 1
            self.info_msg(f"Found {num_rules} access rule(s)")

            if num_rules == 0:
                self.warning("No access rules defined")

        except Exception as e:
            self.error(f"Failed to validate security file: {str(e)}")

    def validate_views(self):
        """Validate view files."""
        print("\\n🔍 Validating views...")

        views_dir = self.module_path / 'views'
        if not views_dir.exists():
            self.warning("No views directory found")
            return

        view_files = list(views_dir.glob('*.xml'))
        if not view_files:
            self.warning("No view XML files found")
            return

        self.info_msg(f"Found {len(view_files)} view file(s)")

        # Check for backend views
        backend_view_files = [f for f in view_files if 'backend' in f.name]
        if not backend_view_files:
            self.warning("No backend views found")
        else:
            self.info_msg("Found backend views")

    def print_results(self):
        """Print validation results."""
        print("\\n" + "=" * 70)
        print("VALIDATION RESULTS")
        print("=" * 70)

        if self.errors:
            print(f"\\n🔴 ERRORS ({len(self.errors)}):")
            for error in self.errors:
                print(f"  {error}")

        if self.warnings:
            print(f"\\n🟡 WARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  {warning}")

        if self.info:
            print(f"\\n🟢 INFO ({len(self.info)}):")
            for info in self.info:
                print(f"  {info}")

        print("\\n" + "=" * 70)

        if self.errors:
            print("\\n❌ VALIDATION FAILED: Please fix errors above")
            return False
        elif self.warnings:
            print("\\n⚠️  VALIDATION PASSED WITH WARNINGS: Consider addressing warnings")
            return True
        else:
            print("\\n✅ VALIDATION PASSED: Module structure looks good!")
            return True

    def validate(self):
        """Run all validations."""
        self.validate_structure()
        self.validate_manifest()
        self.validate_models()
        self.validate_security()
        self.validate_views()

        return self.print_results()


def main():
    parser = argparse.ArgumentParser(
        description='Validate Odoo connector module structure and dependencies'
    )
    parser.add_argument(
        'connector_module_path',
        help='Path to connector module to validate'
    )

    args = parser.parse_args()

    module_path = Path(args.connector_module_path)

    if not module_path.exists():
        print(f"\\n❌ Error: Module path does not exist: {module_path}", file=sys.stderr)
        sys.exit(1)

    if not module_path.is_dir():
        print(f"\\n❌ Error: Path is not a directory: {module_path}", file=sys.stderr)
        sys.exit(1)

    print(f"\\n🚀 Validating Connector Module")
    print(f"   Location: {module_path}\\n")

    validator = ConnectorValidator(module_path)
    success = validator.validate()

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
