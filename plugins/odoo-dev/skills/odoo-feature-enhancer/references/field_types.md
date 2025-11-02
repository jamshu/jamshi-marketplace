# Odoo Field Types Reference

## Basic Field Types

### Char - String field
```python
name = fields.Char(string='Name', required=True, size=128, index=True)
```

### Text - Multi-line text
```python
description = fields.Text(string='Description')
```

### Integer
```python
quantity = fields.Integer(string='Quantity', default=1)
```

### Float
```python
price = fields.Float(string='Price', digits=(10, 2))
```

### Boolean
```python
active = fields.Boolean(string='Active', default=True)
```

### Selection
```python
state = fields.Selection([
    ('draft', 'Draft'),
    ('done', 'Done'),
], string='Status', default='draft')
```

### Date / Datetime
```python
date = fields.Date(string='Date', default=fields.Date.context_today)
datetime = fields.Datetime(string='DateTime', default=fields.Datetime.now)
```

### Monetary
```python
amount = fields.Monetary(string='Amount', currency_field='currency_id')
currency_id = fields.Many2one('res.currency')
```

## Relational Fields

### Many2one - Foreign key
```python
partner_id = fields.Many2one('res.partner', string='Partner', ondelete='cascade')
```

### One2many - Reverse relationship
```python
line_ids = fields.One2many('model.line', 'parent_id', string='Lines')
```

### Many2many
```python
tag_ids = fields.Many2many('model.tag', string='Tags')
```

### Related Field
```python
partner_email = fields.Char(related='partner_id.email', string='Email', store=True, readonly=True)
```

## Computed Fields

```python
total = fields.Float(compute='_compute_total', store=True)

@api.depends('line_ids.amount')
def _compute_total(self):
    for record in self:
        record.total = sum(record.line_ids.mapped('amount'))
```
