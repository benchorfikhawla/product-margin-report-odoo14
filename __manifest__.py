{
    'name': 'Product Margin Report',
    'version': '1.0',
    'summary': 'Calculate product margin between dates',
    'description': "Calculate product margin between dates",
    'category': 'Sales',
    'author': 'Khawla',
    'depends': ['sale_management'],
     'data': [
         'security/sale_margin_security.xml',
         'security/ir.model.access.csv',
        'views/sale_margin_report_views.xml',
     ],
    'installable': True,
    'application': True,
    "license": "LGPL-3",
}
