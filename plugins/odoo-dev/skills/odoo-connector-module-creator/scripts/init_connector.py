#!/usr/bin/env python3
"""
Initialize a new Odoo connector module that extends generic_connector.

Usage:
    python3 init_connector.py <connector_name> [--path <output_path>] [--type <connector_type>]

Arguments:
    connector_name: Name of the connector (e.g., 'shopify', 'amazon', 'woocommerce')
    --path: Output directory (default: current directory)
    --type: Connector type - 'ecommerce', 'logistics', 'accounting', 'crm' (default: 'ecommerce')

Example:
    python3 init_connector.py shopify --path ~/odoo/custom_addons --type ecommerce
"""

import argparse
import os
import sys
from pathlib import Path
from datetime import datetime


CONNECTOR_TYPES = {
    'ecommerce': {
        'description': 'E-commerce platform integration',
        'models': ['product', 'order', 'customer', 'inventory'],
        'sync_direction': 'bidirectional',
    },
    'logistics': {
        'description': 'Distribution and logistics system',
        'models': ['route', 'delivery', 'driver', 'location'],
        'sync_direction': 'bidirectional',
    },
    'accounting': {
        'description': 'Accounting and financial system',
        'models': ['invoice', 'payment', 'account', 'journal'],
        'sync_direction': 'export',
    },
    'crm': {
        'description': 'CRM and marketing platform',
        'models': ['lead', 'opportunity', 'contact', 'campaign'],
        'sync_direction': 'bidirectional',
    }
}


def sanitize_name(name):
    """Convert name to valid Python module name."""
    return name.lower().replace('-', '_').replace(' ', '_')


def create_directory_structure(base_path, connector_name):
    """Create the standard Odoo module directory structure."""
    directories = [
        '',
        'models',
        'views',
        'security',
        'wizards',
        'data',
        'controllers',
        'static/description',
    ]

    for directory in directories:
        path = base_path / directory
        path.mkdir(parents=True, exist_ok=True)

        # Create __init__.py files for Python packages
        if directory in ['', 'models', 'wizards', 'controllers']:
            init_file = path / '__init__.py'
            if not init_file.exists():
                init_file.touch()

    return base_path


def generate_manifest(connector_name, connector_type_info):
    """Generate __manifest__.py content."""
    return f'''# -*- coding: utf-8 -*-
{{
    'name': '{connector_name.title()} Connector',
    'version': '16.0.1.0.0',
    'category': 'Connector',
    'summary': '{connector_type_info["description"]} for {connector_name.title()}',
    'description': """
{connector_name.title()} Connector
{'=' * (len(connector_name) + 10)}

This module provides integration with {connector_name.title()} API.

Features:
---------
* Bidirectional synchronization of data
* Webhook support for real-time updates
* Queue job integration for async operations
* Comprehensive error handling and logging
* Configurable retry mechanisms

Configuration:
--------------
1. Go to Connector > {connector_name.title()} > Backends
2. Create a new backend and configure API credentials
3. Configure synchronization settings
4. Run manual sync or enable scheduled synchronization

Dependencies:
-------------
* generic_connector: Core connector framework
* queue_job: Asynchronous job processing
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'license': 'LGPL-3',
    'depends': [
        'generic_connector',
        'queue_job',
        'stock',  # Common dependency for most connectors
    ],
    'data': [
        # Security
        'security/security.xml',
        'security/ir.model.access.csv',

        # Views
        'views/backend_views.xml',
        'views/binding_views.xml',

        # Wizards
        'wizards/sync_wizard_views.xml',

        # Data
        'data/queue_job_function_data.xml',
        'data/ir_cron_data.xml',

        # Menus (must be last)
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}}
'''


def generate_backend_model(connector_name):
    """Generate backend model (models/backend.py)."""
    module_name = sanitize_name(connector_name)
    class_prefix = ''.join(word.capitalize() for word in connector_name.split('_'))

    return f'''# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import requests
import logging

_logger = logging.getLogger(__name__)


class {class_prefix}Backend(models.Model):
    """
    {connector_name.title()} Backend Configuration.

    Extends generic.backend to provide {connector_name.title()}-specific settings.
    """
    _name = '{module_name}.backend'
    _inherit = 'generic.backend'
    _description = '{connector_name.title()} Backend'
    _backend_type = '{module_name}'

    # API Configuration
    api_url = fields.Char(
        string='API URL',
        required=True,
        default='https://api.{module_name}.com',
        help='Base URL for {connector_name.title()} API'
    )
    api_key = fields.Char(
        string='API Key',
        required=True,
        help='API key for authentication'
    )
    api_secret = fields.Char(
        string='API Secret',
        help='API secret for authentication (if required)'
    )

    # OAuth Configuration (if applicable)
    oauth_client_id = fields.Char(string='OAuth Client ID')
    oauth_client_secret = fields.Char(string='OAuth Client Secret')
    access_token = fields.Char(string='Access Token', readonly=True)
    refresh_token = fields.Char(string='Refresh Token', readonly=True)
    token_expires_at = fields.Datetime(string='Token Expires At', readonly=True)

    # Synchronization Settings
    import_products_from_date = fields.Datetime(
        string='Import Products From',
        help='Only import products created/modified after this date'
    )
    import_orders_from_date = fields.Datetime(
        string='Import Orders From',
        help='Only import orders created after this date'
    )

    # Rate Limiting
    rate_limit_calls = fields.Integer(
        string='Rate Limit (calls)',
        default=100,
        help='Maximum API calls per time window'
    )
    rate_limit_window = fields.Integer(
        string='Rate Limit Window (seconds)',
        default=60,
        help='Time window for rate limiting in seconds'
    )

    # Advanced Settings
    webhook_secret = fields.Char(
        string='Webhook Secret',
        help='Secret for validating webhook signatures'
    )
    default_warehouse_id = fields.Many2one(
        'stock.warehouse',
        string='Default Warehouse',
        help='Default warehouse for inventory operations'
    )

    @api.constrains('api_url')
    def _check_api_url(self):
        """Validate API URL format."""
        for backend in self:
            if backend.api_url and not backend.api_url.startswith(('http://', 'https://')):
                raise ValidationError(_('API URL must start with http:// or https://'))

    def action_test_connection(self):
        """Test connection to {connector_name.title()} API."""
        self.ensure_one()
        try:
            # Get adapter and test connection
            adapter = self.get_adapter('{module_name}.backend')
            result = adapter.test_connection()

            if result.get('success'):
                return {{
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {{
                        'title': _('Connection Successful'),
                        'message': _('Successfully connected to {connector_name.title()} API'),
                        'type': 'success',
                        'sticky': False,
                    }}
                }}
            else:
                raise ValidationError(_(
                    'Connection failed: %s'
                ) % result.get('error', 'Unknown error'))

        except Exception as e:
            raise ValidationError(_(
                'Connection test failed: %s'
            ) % str(e))

    def _get_api_headers(self):
        """Get headers for API requests."""
        self.ensure_one()
        headers = {{
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }}

        if self.api_key:
            headers['Authorization'] = f'Bearer {{self.api_key}}'

        return headers

    def action_sync_all(self):
        """Trigger synchronization for all entity types."""
        self.ensure_one()

        # Queue sync jobs for different entities
        self.with_delay().sync_products()
        self.with_delay().sync_orders()
        self.with_delay().sync_customers()

        return {{
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {{
                'title': _('Synchronization Started'),
                'message': _('Sync jobs have been queued'),
                'type': 'info',
                'sticky': False,
            }}
        }}

    def sync_products(self):
        """Synchronize products from {connector_name.title()}."""
        self.ensure_one()
        _logger.info('Starting product synchronization for backend %s', self.name)
        # Implementation will be in the importer
        pass

    def sync_orders(self):
        """Synchronize orders from {connector_name.title()}."""
        self.ensure_one()
        _logger.info('Starting order synchronization for backend %s', self.name)
        # Implementation will be in the importer
        pass

    def sync_customers(self):
        """Synchronize customers from {connector_name.title()}."""
        self.ensure_one()
        _logger.info('Starting customer synchronization for backend %s', self.name)
        # Implementation will be in the importer
        pass
'''


def generate_adapter_model(connector_name):
    """Generate adapter model (models/adapter.py)."""
    module_name = sanitize_name(connector_name)
    class_prefix = ''.join(word.capitalize() for word in connector_name.split('_'))

    return f'''# -*- coding: utf-8 -*-
from odoo.addons.generic_connector.components.adapter import GenericAdapter
import requests
import logging

_logger = logging.getLogger(__name__)


class {class_prefix}Adapter(GenericAdapter):
    """
    Adapter for {connector_name.title()} API.

    Handles all HTTP communication with {connector_name.title()} API endpoints.
    """
    _name = '{module_name}.adapter'
    _inherit = 'generic.adapter'
    _usage = '{module_name}.adapter'

    def __init__(self, env):
        super().__init__(env)
        self.base_url = None
        self.headers = {{}}

    def _build_url(self, endpoint):
        """Build full URL for API endpoint."""
        if not self.base_url:
            self.base_url = self.backend_record.api_url.rstrip('/')
        return f'{{self.base_url}}/{{endpoint.lstrip("/")}}'

    def _get_headers(self):
        """Get headers for API requests."""
        if not self.headers:
            self.headers = self.backend_record._get_api_headers()
        return self.headers

    def _make_request(self, method, endpoint, data=None, params=None):
        """
        Make HTTP request to {connector_name.title()} API.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            data: Request body data (for POST/PUT)
            params: URL query parameters

        Returns:
            dict: Response data

        Raises:
            requests.HTTPError: If request fails
        """
        url = self._build_url(endpoint)
        headers = self._get_headers()

        _logger.debug('%s request to %s', method, url)

        try:
            response = requests.request(
                method=method,
                url=url,
                json=data,
                params=params,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()

            return response.json() if response.content else {{}}

        except requests.exceptions.RequestException as e:
            _logger.error('API request failed: %s', str(e))
            if hasattr(e, 'response') and e.response is not None:
                _logger.error('Response content: %s', e.response.text)
            raise

    def test_connection(self):
        """Test API connection."""
        try:
            # Attempt to fetch backend info or health check
            result = self._make_request('GET', '/health')  # Adjust endpoint as needed
            return {{'success': True, 'data': result}}
        except Exception as e:
            return {{'success': False, 'error': str(e)}}

    # CRUD operations for products
    def get_product(self, external_id):
        """Get product by external ID."""
        return self._make_request('GET', f'/products/{{external_id}}')

    def get_products(self, filters=None):
        """Get list of products."""
        return self._make_request('GET', '/products', params=filters)

    def create_product(self, data):
        """Create product."""
        return self._make_request('POST', '/products', data=data)

    def update_product(self, external_id, data):
        """Update product."""
        return self._make_request('PUT', f'/products/{{external_id}}', data=data)

    def delete_product(self, external_id):
        """Delete product."""
        return self._make_request('DELETE', f'/products/{{external_id}}')

    # CRUD operations for orders
    def get_order(self, external_id):
        """Get order by external ID."""
        return self._make_request('GET', f'/orders/{{external_id}}')

    def get_orders(self, filters=None):
        """Get list of orders."""
        return self._make_request('GET', '/orders', params=filters)

    def create_order(self, data):
        """Create order."""
        return self._make_request('POST', '/orders', data=data)

    def update_order(self, external_id, data):
        """Update order."""
        return self._make_request('PUT', f'/orders/{{external_id}}', data=data)

    # CRUD operations for customers
    def get_customer(self, external_id):
        """Get customer by external ID."""
        return self._make_request('GET', f'/customers/{{external_id}}')

    def get_customers(self, filters=None):
        """Get list of customers."""
        return self._make_request('GET', '/customers', params=filters)

    def create_customer(self, data):
        """Create customer."""
        return self._make_request('POST', '/customers', data=data)

    def update_customer(self, external_id, data):
        """Update customer."""
        return self._make_request('PUT', f'/customers/{{external_id}}', data=data)
'''


def generate_product_binding(connector_name):
    """Generate product binding model."""
    module_name = sanitize_name(connector_name)
    class_prefix = ''.join(word.capitalize() for word in connector_name.split('_'))

    return f'''# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class {class_prefix}ProductBinding(models.Model):
    """
    Binding between Odoo product.template and {connector_name.title()} products.
    """
    _name = '{module_name}.product.template'
    _inherit = 'generic.binding'
    _inherits = {{'product.template': 'odoo_id'}}
    _description = '{connector_name.title()} Product Binding'

    odoo_id = fields.Many2one(
        comodel_name='product.template',
        string='Product',
        required=True,
        ondelete='cascade'
    )

    # {connector_name.title()}-specific fields
    external_sku = fields.Char(string='External SKU', readonly=True)
    external_barcode = fields.Char(string='External Barcode', readonly=True)
    external_category_id = fields.Char(string='External Category ID')

    # Sync metadata
    sync_date = fields.Datetime(string='Last Sync Date', readonly=True)
    external_created_at = fields.Datetime(string='Created in {connector_name.title()}', readonly=True)
    external_updated_at = fields.Datetime(string='Updated in {connector_name.title()}', readonly=True)

    _sql_constraints = [
        ('backend_external_uniq', 'unique(backend_id, external_id)',
         'A product binding with the same external ID already exists for this backend.')
    ]

    @api.model
    def import_record(self, backend, external_id):
        """Import a single product from {connector_name.title()}."""
        with backend.work_on(self._name) as work:
            importer = work.component(usage='record.importer')
            return importer.run(external_id)

    @api.model
    def import_batch(self, backend, filters=None):
        """Import products in batch from {connector_name.title()}."""
        with backend.work_on(self._name) as work:
            importer = work.component(usage='batch.importer')
            return importer.run(filters=filters)

    def export_record(self):
        """Export product to {connector_name.title()}."""
        self.ensure_one()
        with self.backend_id.work_on(self._name) as work:
            exporter = work.component(usage='record.exporter')
            return exporter.run(self)
'''


def generate_init_files(connector_name):
    """Generate __init__.py files."""
    module_name = sanitize_name(connector_name)

    main_init = f'''# -*- coding: utf-8 -*-
from . import models
from . import wizards
from . import controllers
'''

    models_init = f'''# -*- coding: utf-8 -*-
from . import backend
from . import adapter
from . import product_binding
# Add more model imports as needed
'''

    wizards_init = f'''# -*- coding: utf-8 -*-
from . import sync_wizard
'''

    controllers_init = f'''# -*- coding: utf-8 -*-
from . import webhook_controller
'''

    return {{
        '__init__.py': main_init,
        'models/__init__.py': models_init,
        'wizards/__init__.py': wizards_init,
        'controllers/__init__.py': controllers_init,
    }}


def generate_security_files(connector_name):
    """Generate security configuration files."""
    module_name = sanitize_name(connector_name)

    security_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- Security Groups -->
    <record id="group_{module_name}_user" model="res.groups">
        <field name="name">{connector_name.title()} User</field>
        <field name="category_id" ref="base.module_category_connector"/>
        <field name="implied_ids" eval="[(4, ref('base.group_user'))]"/>
    </record>

    <record id="group_{module_name}_manager" model="res.groups">
        <field name="name">{connector_name.title()} Manager</field>
        <field name="category_id" ref="base.module_category_connector"/>
        <field name="implied_ids" eval="[(4, ref('group_{module_name}_user'))]"/>
    </record>
</odoo>
'''

    access_csv = f'''id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_{module_name}_backend_user,{module_name}.backend user,model_{module_name}_backend,group_{module_name}_user,1,0,0,0
access_{module_name}_backend_manager,{module_name}.backend manager,model_{module_name}_backend,group_{module_name}_manager,1,1,1,1
access_{module_name}_product_template_user,{module_name}.product.template user,model_{module_name}_product_template,group_{module_name}_user,1,0,0,0
access_{module_name}_product_template_manager,{module_name}.product.template manager,model_{module_name}_product_template,group_{module_name}_manager,1,1,1,1
'''

    return {{
        'security/security.xml': security_xml,
        'security/ir.model.access.csv': access_csv,
    }}


def generate_view_files(connector_name):
    """Generate XML view files."""
    module_name = sanitize_name(connector_name)

    backend_views = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- Backend Form View -->
    <record id="view_{module_name}_backend_form" model="ir.ui.view">
        <field name="name">{module_name}.backend.form</field>
        <field name="model">{module_name}.backend</field>
        <field name="arch" type="xml">
            <form string="{connector_name.title()} Backend">
                <header>
                    <button name="action_test_connection"
                            type="object"
                            string="Test Connection"
                            class="oe_highlight"/>
                    <button name="action_sync_all"
                            type="object"
                            string="Sync All"
                            class="oe_highlight"/>
                </header>
                <sheet>
                    <div class="oe_title">
                        <h1>
                            <field name="name" placeholder="Backend Name"/>
                        </h1>
                    </div>
                    <group>
                        <group name="api_config" string="API Configuration">
                            <field name="api_url"/>
                            <field name="api_key" password="True"/>
                            <field name="api_secret" password="True"/>
                        </group>
                        <group name="sync_config" string="Sync Configuration">
                            <field name="import_products_from_date"/>
                            <field name="import_orders_from_date"/>
                            <field name="default_warehouse_id"/>
                        </group>
                    </group>
                    <notebook>
                        <page name="oauth" string="OAuth Settings">
                            <group>
                                <group>
                                    <field name="oauth_client_id"/>
                                    <field name="oauth_client_secret" password="True"/>
                                </group>
                                <group>
                                    <field name="access_token" readonly="1"/>
                                    <field name="refresh_token" readonly="1"/>
                                    <field name="token_expires_at" readonly="1"/>
                                </group>
                            </group>
                        </page>
                        <page name="advanced" string="Advanced Settings">
                            <group>
                                <group string="Rate Limiting">
                                    <field name="rate_limit_calls"/>
                                    <field name="rate_limit_window"/>
                                </group>
                                <group string="Webhooks">
                                    <field name="webhook_secret" password="True"/>
                                </group>
                            </group>
                        </page>
                    </notebook>
                </sheet>
            </form>
        </field>
    </record>

    <!-- Backend Tree View -->
    <record id="view_{module_name}_backend_tree" model="ir.ui.view">
        <field name="name">{module_name}.backend.tree</field>
        <field name="model">{module_name}.backend</field>
        <field name="arch" type="xml">
            <tree string="{connector_name.title()} Backends">
                <field name="name"/>
                <field name="api_url"/>
                <field name="default_warehouse_id"/>
            </tree>
        </field>
    </record>

    <!-- Backend Action -->
    <record id="action_{module_name}_backend" model="ir.actions.act_window">
        <field name="name">{connector_name.title()} Backends</field>
        <field name="res_model">{module_name}.backend</field>
        <field name="view_mode">tree,form</field>
    </record>
</odoo>
'''

    binding_views = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- Product Binding Form View -->
    <record id="view_{module_name}_product_template_form" model="ir.ui.view">
        <field name="name">{module_name}.product.template.form</field>
        <field name="model">{module_name}.product.template</field>
        <field name="arch" type="xml">
            <form string="{connector_name.title()} Product">
                <sheet>
                    <group>
                        <group>
                            <field name="name"/>
                            <field name="external_id"/>
                            <field name="backend_id"/>
                        </group>
                        <group>
                            <field name="external_sku"/>
                            <field name="external_barcode"/>
                            <field name="sync_date"/>
                        </group>
                    </group>
                </sheet>
            </form>
        </field>
    </record>

    <!-- Product Binding Tree View -->
    <record id="view_{module_name}_product_template_tree" model="ir.ui.view">
        <field name="name">{module_name}.product.template.tree</field>
        <field name="model">{module_name}.product.template</field>
        <field name="arch" type="xml">
            <tree string="{connector_name.title()} Products">
                <field name="name"/>
                <field name="external_id"/>
                <field name="backend_id"/>
                <field name="sync_date"/>
            </tree>
        </field>
    </record>

    <!-- Product Binding Action -->
    <record id="action_{module_name}_product_template" model="ir.actions.act_window">
        <field name="name">{connector_name.title()} Products</field>
        <field name="res_model">{module_name}.product.template</field>
        <field name="view_mode">tree,form</field>
    </record>
</odoo>
'''

    menu_views = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- Main Menu -->
    <menuitem id="menu_{module_name}_root"
              name="{connector_name.title()}"
              parent="generic_connector.menu_connector_root"
              sequence="10"/>

    <!-- Configuration Menu -->
    <menuitem id="menu_{module_name}_config"
              name="Configuration"
              parent="menu_{module_name}_root"
              sequence="100"/>

    <menuitem id="menu_{module_name}_backend"
              name="Backends"
              parent="menu_{module_name}_config"
              action="action_{module_name}_backend"
              sequence="10"/>

    <!-- Data Menu -->
    <menuitem id="menu_{module_name}_data"
              name="Data"
              parent="menu_{module_name}_root"
              sequence="10"/>

    <menuitem id="menu_{module_name}_products"
              name="Products"
              parent="menu_{module_name}_data"
              action="action_{module_name}_product_template"
              sequence="10"/>
</odoo>
'''

    return {{
        'views/backend_views.xml': backend_views,
        'views/binding_views.xml': binding_views,
        'views/menu_views.xml': menu_views,
    }}


def generate_wizard_files(connector_name):
    """Generate wizard files."""
    module_name = sanitize_name(connector_name)
    class_prefix = ''.join(word.capitalize() for word in connector_name.split('_'))

    wizard_py = f'''# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class {class_prefix}SyncWizard(models.TransientModel):
    """Wizard for manual synchronization."""
    _name = '{module_name}.sync.wizard'
    _description = '{connector_name.title()} Sync Wizard'

    backend_id = fields.Many2one(
        '{module_name}.backend',
        string='Backend',
        required=True,
        default=lambda self: self._default_backend_id()
    )

    sync_products = fields.Boolean(string='Sync Products', default=True)
    sync_orders = fields.Boolean(string='Sync Orders', default=True)
    sync_customers = fields.Boolean(string='Sync Customers', default=False)

    from_date = fields.Datetime(string='From Date')
    to_date = fields.Datetime(string='To Date')

    def _default_backend_id(self):
        """Get default backend from context."""
        backend_id = self.env.context.get('active_id')
        if backend_id and self.env.context.get('active_model') == '{module_name}.backend':
            return backend_id
        return False

    def action_sync(self):
        """Execute synchronization."""
        self.ensure_one()

        if not (self.sync_products or self.sync_orders or self.sync_customers):
            raise UserError(_('Please select at least one entity to synchronize.'))

        # Queue sync jobs
        if self.sync_products:
            self.backend_id.with_delay().sync_products()

        if self.sync_orders:
            self.backend_id.with_delay().sync_orders()

        if self.sync_customers:
            self.backend_id.with_delay().sync_customers()

        return {{
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {{
                'title': _('Synchronization Started'),
                'message': _('Sync jobs have been queued for execution'),
                'type': 'success',
                'sticky': False,
            }}
        }}
'''

    wizard_view = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_{module_name}_sync_wizard_form" model="ir.ui.view">
        <field name="name">{module_name}.sync.wizard.form</field>
        <field name="model">{module_name}.sync.wizard</field>
        <field name="arch" type="xml">
            <form string="Synchronize {connector_name.title()}">
                <group>
                    <field name="backend_id"/>
                </group>
                <group string="Entities to Sync">
                    <field name="sync_products"/>
                    <field name="sync_orders"/>
                    <field name="sync_customers"/>
                </group>
                <group string="Date Range (Optional)">
                    <field name="from_date"/>
                    <field name="to_date"/>
                </group>
                <footer>
                    <button string="Start Sync"
                            name="action_sync"
                            type="object"
                            class="btn-primary"/>
                    <button string="Cancel"
                            class="btn-secondary"
                            special="cancel"/>
                </footer>
            </form>
        </field>
    </record>

    <record id="action_{module_name}_sync_wizard" model="ir.actions.act_window">
        <field name="name">Synchronize</field>
        <field name="res_model">{module_name}.sync.wizard</field>
        <field name="view_mode">form</field>
        <field name="target">new</field>
    </record>
</odoo>
'''

    return {{
        'wizards/sync_wizard.py': wizard_py,
        'wizards/sync_wizard_views.xml': wizard_view,
    }}


def generate_data_files(connector_name):
    """Generate data files (cron, queue jobs)."""
    module_name = sanitize_name(connector_name)

    cron_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <data noupdate="1">
        <!-- Scheduled action for product sync -->
        <record id="ir_cron_{module_name}_sync_products" model="ir.cron">
            <field name="name">{connector_name.title()}: Sync Products</field>
            <field name="model_id" ref="model_{module_name}_backend"/>
            <field name="state">code</field>
            <field name="code">
                backends = env['{{module_name}}.backend'].search([])
                for backend in backends:
                    backend.sync_products()
            </field>
            <field name="interval_number">1</field>
            <field name="interval_type">hours</field>
            <field name="numbercall">-1</field>
            <field name="active" eval="False"/>
        </record>

        <!-- Scheduled action for order sync -->
        <record id="ir_cron_{module_name}_sync_orders" model="ir.cron">
            <field name="name">{connector_name.title()}: Sync Orders</field>
            <field name="model_id" ref="model_{module_name}_backend"/>
            <field name="state">code</field>
            <field name="code">
                backends = env['{{module_name}}.backend'].search([])
                for backend in backends:
                    backend.sync_orders()
            </field>
            <field name="interval_number">30</field>
            <field name="interval_type">minutes</field>
            <field name="numbercall">-1</field>
            <field name="active" eval="False"/>
        </record>
    </data>
</odoo>
'''

    queue_job_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <data noupdate="1">
        <!-- Queue Job Functions -->
        <record id="queue_job_function_sync_products" model="queue.job.function">
            <field name="name">{module_name}.backend.sync_products</field>
            <field name="channel_id" ref="queue_job.channel_root"/>
            <field name="retry_pattern">{{1: 60, 5: 300, 10: 600}}</field>
        </record>

        <record id="queue_job_function_sync_orders" model="queue.job.function">
            <field name="name">{module_name}.backend.sync_orders</field>
            <field name="channel_id" ref="queue_job.channel_root"/>
            <field name="retry_pattern">{{1: 60, 5: 300, 10: 600}}</field>
        </record>

        <record id="queue_job_function_sync_customers" model="queue.job.function">
            <field name="name">{module_name}.backend.sync_customers</field>
            <field name="channel_id" ref="queue_job.channel_root"/>
            <field name="retry_pattern">{{1: 60, 5: 300, 10: 600}}</field>
        </record>
    </data>
</odoo>
'''

    return {{
        'data/ir_cron_data.xml': cron_xml,
        'data/queue_job_function_data.xml': queue_job_xml,
    }}


def generate_readme(connector_name, connector_type_info):
    """Generate README.md."""
    return f'''# {connector_name.title()} Connector

{connector_type_info["description"]} for Odoo 16.

## Features

- **Bidirectional Sync**: Automatically synchronize data between Odoo and {connector_name.title()}
- **Webhook Support**: Real-time updates via webhooks
- **Queue Jobs**: Async processing for reliable synchronization
- **Rate Limiting**: Built-in API rate limit handling
- **Error Recovery**: Automatic retry with configurable patterns
- **Multi-Backend**: Support multiple {connector_name.title()} accounts

## Installation

1. Ensure `generic_connector` and `queue_job` modules are installed
2. Install this module: `{sanitize_name(connector_name)}`
3. Restart the Odoo server

## Configuration

1. Go to **Connector > {connector_name.title()} > Backends**
2. Create a new backend
3. Configure API credentials:
   - API URL
   - API Key
   - API Secret (if required)
4. Test the connection using "Test Connection" button
5. Configure synchronization settings

## Usage

### Manual Synchronization

1. Open a backend record
2. Click "Sync All" button to synchronize all entities
3. Or use the sync wizard for selective synchronization

### Scheduled Synchronization

1. Go to **Settings > Technical > Automation > Scheduled Actions**
2. Enable the cron jobs for {connector_name.title()}:
   - `{connector_name.title()}: Sync Products`
   - `{connector_name.title()}: Sync Orders`

### Webhook Configuration

1. In your {connector_name.title()} account, configure webhook URL:
   ```
   https://your-odoo-domain.com/{sanitize_name(connector_name)}/webhook
   ```
2. Set the webhook secret in the backend configuration

## Development

### Adding New Entities

1. Create binding model in `models/` (e.g., `order_binding.py`)
2. Create views in `views/` (e.g., `order_views.xml`)
3. Add adapter methods in `models/adapter.py`
4. Implement importer/exporter components
5. Update `__manifest__.py` dependencies

### Testing

Run tests with:
```bash
odoo-bin -c odoo.conf -d test_db --test-enable --stop-after-init -u {sanitize_name(connector_name)}
```

## Architecture

This module extends the `generic_connector` framework:

- **Backend Model**: Configuration and orchestration
- **Adapter**: HTTP client for API communication
- **Bindings**: Link Odoo records to external entities
- **Importers/Exporters**: Data transformation and synchronization logic

## Support

For issues and questions, contact your Odoo administrator.

## License

LGPL-3

## Credits

- Developed by: Your Company
- Based on: generic_connector framework
'''


def create_connector_module(connector_name, output_path, connector_type):
    """Create complete connector module structure."""
    module_name = sanitize_name(connector_name)
    connector_type_info = CONNECTOR_TYPES.get(connector_type, CONNECTOR_TYPES['ecommerce'])

    # Create base directory
    module_path = Path(output_path) / f'{{module_name}}_connector'
    print(f"\\n🚀 Creating {{connector_name.title()}} Connector Module")
    print(f"   Type: {{connector_type_info['description']}}")
    print(f"   Location: {{module_path}}\\n")

    # Create directory structure
    create_directory_structure(module_path, connector_name)

    # Generate and write files
    files_to_create = {{}}

    # Manifest
    files_to_create['__manifest__.py'] = generate_manifest(connector_name, connector_type_info)

    # Models
    files_to_create['models/backend.py'] = generate_backend_model(connector_name)
    files_to_create['models/adapter.py'] = generate_adapter_model(connector_name)
    files_to_create['models/product_binding.py'] = generate_product_binding(connector_name)

    # Init files
    init_files = generate_init_files(connector_name)
    files_to_create.update(init_files)

    # Security
    security_files = generate_security_files(connector_name)
    files_to_create.update(security_files)

    # Views
    view_files = generate_view_files(connector_name)
    files_to_create.update(view_files)

    # Wizards
    wizard_files = generate_wizard_files(connector_name)
    files_to_create.update(wizard_files)

    # Data
    data_files = generate_data_files(connector_name)
    files_to_create.update(data_files)

    # README
    files_to_create['README.md'] = generate_readme(connector_name, connector_type_info)

    # Write all files
    for file_path, content in files_to_create.items():
        full_path = module_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)

        print(f"✅ Created: {{file_path}}")

    print(f"\\n✅ Module '{{module_name}}_connector' created successfully!")
    print(f"\\nNext steps:")
    print(f"1. Review and customize the generated code")
    print(f"2. Implement importer/exporter components")
    print(f"3. Add unit tests")
    print(f"4. Update API endpoints in adapter.py")
    print(f"5. Configure webhook controller")
    print(f"\\nModule location: {{module_path}}")

    return module_path


def main():
    parser = argparse.ArgumentParser(
        description='Initialize a new Odoo connector module extending generic_connector'
    )
    parser.add_argument(
        'connector_name',
        help='Name of the connector (e.g., shopify, amazon, woocommerce)'
    )
    parser.add_argument(
        '--path',
        default='.',
        help='Output directory (default: current directory)'
    )
    parser.add_argument(
        '--type',
        choices=list(CONNECTOR_TYPES.keys()),
        default='ecommerce',
        help='Connector type (default: ecommerce)'
    )

    args = parser.parse_args()

    try:
        create_connector_module(
            connector_name=args.connector_name,
            output_path=args.path,
            connector_type=args.type
        )
    except Exception as e:
        print(f"\\n❌ Error: {{str(e)}}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
