import base64
import io

from odoo import api, fields, models
from odoo.exceptions import UserError

try:
    import xlsxwriter
except Exception:  # pragma: no cover
    xlsxwriter = None


class SaleMarginReport(models.TransientModel):
    _name = 'sale.margin.report'
    _description = 'Sale Margin Report Wizard'

    date_start = fields.Date(string="Start Date", required=True)
    date_end = fields.Date(string="End Date", required=True)
    currency_id = fields.Many2one(
        'res.currency',
        string="Currency",
        default=lambda self: self.env.company.currency_id,
        readonly=True,
    )
    line_ids = fields.One2many('sale.margin.report.line', 'report_id', string="Report Lines")
    total_sales = fields.Monetary(string="Total Sales", currency_field='currency_id', compute="_compute_totals")
    total_cost = fields.Monetary(string="Total Cost", currency_field='currency_id', compute="_compute_totals")
    total_margin = fields.Monetary(string="Total Margin", currency_field='currency_id', compute="_compute_totals")

    @api.depends('line_ids.total_sales', 'line_ids.total_cost', 'line_ids.margin')
    def _compute_totals(self):
        for rec in self:
            lines = rec.line_ids
            rec.total_sales = sum(lines.mapped('total_sales'))
            rec.total_cost = sum(lines.mapped('total_cost'))
            rec.total_margin = sum(lines.mapped('margin'))

    def action_calculate(self):
        self.ensure_one()
        company = self.env.company
        company_currency = company.currency_id

        self.line_ids.unlink()

        domain = [
            ('order_id.state', 'in', ['sale', 'done']),
            ('order_id.date_order', '>=', self.date_start),
            ('order_id.date_order', '<=', self.date_end),
        ]
        sale_lines = self.env['sale.order.line'].search(domain)

        by_product = {}
        for line in sale_lines:
            product = line.product_id
            if not product:
                continue

            qty = line.product_uom_qty or 0.0
            if not qty:
                continue

            bucket = by_product.setdefault(
                product.id,
                {
                    'product': product,
                    'quantity_sold': 0.0,
                    'sale_price_total': 0.0,
                    'total_sales': 0.0,
                    'total_cost': 0.0,
                },
            )

            order = line.order_id
            order_currency = order.currency_id
            order_date = fields.Date.to_date(order.date_order or fields.Datetime.now())

            subtotal = line.price_subtotal  # untaxed
            price_unit = line.price_unit
            if order_currency and order_currency != company_currency:
                subtotal = order_currency._convert(subtotal, company_currency, company, order_date)
                price_unit = order_currency._convert(price_unit, company_currency, company, order_date)

            bucket['quantity_sold'] += qty
            bucket['sale_price_total'] += price_unit * qty
            bucket['total_sales'] += subtotal
            bucket['total_cost'] += product.standard_price * qty

        lines_to_create = []
        for vals in by_product.values():
            qty = vals['quantity_sold'] or 0.0
            sale_price = (vals['sale_price_total'] / qty) if qty else 0.0
            total_sales = vals['total_sales']
            total_cost = vals['total_cost']
            lines_to_create.append(
                {
                    'report_id': self.id,
                    'product_id': vals['product'].id,
                    'quantity_sold': qty,
                    'sale_price': sale_price,
                    'total_sales': total_sales,
                    'total_cost': total_cost,
                    'margin': total_sales - total_cost,
                }
            )
        if lines_to_create:
            self.env['sale.margin.report.line'].create(lines_to_create)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale Margin Report',
            'res_model': 'sale.margin.report',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
            'context': dict(self.env.context),
        }

    def action_export_excel(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError("Nothing to export. Click Calculate first.")
        if xlsxwriter is None:
            raise UserError("XLSX export is not available (missing dependency: xlsxwriter).")

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet("Sale Margin")

        headers = ["Product", "Qty", "Sale Price", "Cost Price", "Sales", "Cost", "Margin"]
        for col, header in enumerate(headers):
            sheet.write(0, col, header)

        money_fmt = workbook.add_format({'num_format': '#,##0.00'})
        row = 1
        for line in self.line_ids:
           
            sheet.write(row, 0, line.product_id.display_name or '')
            sheet.write_number(row, 1, line.quantity_sold or 0.0)
            sheet.write_number(row, 2, line.sale_price or 0.0, money_fmt)
            sheet.write_number(row, 3, line.cost_price or 0.0, money_fmt)   # Cost Price
            sheet.write_number(row, 4, line.total_sales or 0.0, money_fmt)  # Sales
            sheet.write_number(row, 5, line.total_cost or 0.0, money_fmt)   # Cost
            sheet.write_number(row, 6, line.margin or 0.0, money_fmt)       # Margin
            row += 1

        # Totals
        sheet.write(row, 0, "TOTAL")
        sheet.write_number(row, 4, self.total_sales or 0.0, money_fmt)
        sheet.write_number(row, 5, self.total_cost or 0.0, money_fmt)
        sheet.write_number(row, 6, self.total_margin or 0.0, money_fmt)

        workbook.close()
        output.seek(0)

        attachment = self.env['ir.attachment'].create({
            'name': 'sale_margin_report.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }


class SaleMarginReportLine(models.TransientModel):
    _name = 'sale.margin.report.line'
    _description = 'Sale Margin Report Line'

    report_id = fields.Many2one('sale.margin.report', string="Report")
    product_id = fields.Many2one('product.product', string="Product")
    quantity_sold = fields.Float(string="Quantity Sold")
    total_sales = fields.Monetary(string="Total Sales", currency_field='currency_id')
    total_cost = fields.Monetary(string="Total Cost", currency_field='currency_id')
    margin = fields.Monetary(string="Margin", currency_field='currency_id')
    cost_price = fields.Float(string="Cost Price", related='product_id.standard_price', readonly=True)
    sale_price = fields.Monetary(string="Sale Price (Orders)", currency_field='currency_id', readonly=True)
    currency_id = fields.Many2one(related='report_id.currency_id', readonly=True)
