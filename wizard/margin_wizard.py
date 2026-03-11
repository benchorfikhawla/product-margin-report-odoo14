from odoo import models, fields, api
import base64
import io
import xlsxwriter


class ProductMarginWizard(models.TransientModel):
    _name = 'product.margin.wizard'
    _description = 'Product Margin Report'

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)

    result_lines = fields.One2many(
        'product.margin.line',
        'wizard_id',
        string="Results"
    )

    total_margin = fields.Float(string="Total Margin", compute="_compute_total")

    @api.depends('result_lines.margin')
    def _compute_total(self):
        for rec in self:
            rec.total_margin = sum(rec.result_lines.mapped('margin'))

    def action_calculate(self):
        self.result_lines.unlink()

        domain = [
            ('order_id.state', 'in', ['sale', 'done']),
            ('order_id.date_order', '>=', self.date_from),
            ('order_id.date_order', '<=', self.date_to),
        ]

        lines = self.env['sale.order.line'].search(domain)

        products_data = {}

        for line in lines:
            product = line.product_id

            if product.id not in products_data:
                products_data[product.id] = {
                    'quantity': 0,
                    'sales': 0,
                    'cost': 0,
                }

            products_data[product.id]['quantity'] += line.product_uom_qty
            products_data[product.id]['sales'] += line.price_subtotal
            products_data[product.id]['cost'] += line.product_uom_qty * product.standard_price

        for product_id, data in products_data.items():
            margin_value = data['sales'] - data['cost']
            margin_percent = 0
            if data['sales']:
                margin_percent = (margin_value / data['sales']) * 100

            self.env['product.margin.line'].create({
                'wizard_id': self.id,
                'product_id': product_id,
                'quantity_sold': data['quantity'],
                'total_sales': data['sales'],
                'total_cost': data['cost'],
                'margin': margin_value,
                'margin_percent': margin_percent,
            })

    def action_export_excel(self):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        sheet = workbook.add_worksheet("Margin Report")

        headers = ["Product", "Qty", "Sales", "Cost", "Margin", "Margin %"]

        for col, header in enumerate(headers):
            sheet.write(0, col, header)

        row = 1
        for line in self.result_lines:
            sheet.write(row, 0, line.product_id.name)
            sheet.write(row, 1, line.quantity_sold)
            sheet.write(row, 2, line.total_sales)
            sheet.write(row, 3, line.total_cost)
            sheet.write(row, 4, line.margin)
            sheet.write(row, 5, line.margin_percent)
            row += 1

        workbook.close()
        output.seek(0)

        file_data = base64.b64encode(output.read())

        attachment = self.env['ir.attachment'].create({
            'name': 'margin_report.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': self._name,
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def action_print_pdf(self):
        return self.env.ref(
            'product_margin_report.action_product_margin_pdf'
        ).report_action(self)


class ProductMarginLine(models.TransientModel):
    _name = 'product.margin.line'
    _description = 'Product Margin Line'

    wizard_id = fields.Many2one('product.margin.wizard')
    product_id = fields.Many2one('product.product', string="Product")
    quantity_sold = fields.Float(string="Quantity Sold")
    total_sales = fields.Float(string="Total Sales")
    total_cost = fields.Float(string="Total Cost")
    margin = fields.Float(string="Margin")
    margin_percent = fields.Float(string="Margin %")
