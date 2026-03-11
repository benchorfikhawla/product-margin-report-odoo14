# Product Margin Report (Odoo 14)

Calculate product margin between two dates from confirmed sales orders, and export the result to Excel.

## Features

- Wizard accessible from **Sales → Sale Margin Report**
- Aggregation by product variant (`product.product`)
- Shows:
  - Quantity sold
  - **Sale Price (Orders)**: weighted average of `sale.order.line.price_unit`
  - Total Sales (untaxed): sum of `sale.order.line.price_subtotal`
  - Total Cost: `standard_price * qty`
  - Margin = Total Sales − Total Cost
  - Cost Price (`standard_price`)
- Totals at the top (Total Sales / Total Cost / Total Margin)
- Export to XLSX (Excel)

## How it works (important)

- Only sales order lines in state **Sale** or **Done** are included.
- Totals use **untaxed** amounts (`price_subtotal`) to match the “Unit Price” logic.
- If an order is in a different currency than the company currency, amounts are converted to the **company currency** using the order date.
- Cost is based on the current `standard_price` of the product (no historical cost tracking).

## Installation

1. Copy the module to your addons path:
   - `custom_addons/product_margin_report`
2. Restart Odoo
3. Apps → **Update Apps List**
4. Install **Product Margin Report**

### Python dependency (Export Excel)

Export requires `xlsxwriter` in the **Odoo runtime environment**.

- If you see: *“XLSX export is not available (missing dependency: xlsxwriter).”*
  install the package in the container / venv running Odoo:
  - `pip3 install XlsxWriter`

## Usage

1. Go to **Sales → Sale Margin Report**
2. Select **Start Date** and **End Date**
3. Click **Calculate**
4. (Optional) Click **Export Excel**

## Security / Access rights

The menu and models are accessible to **Sales: User** (`sales_team.group_sale_salesman`).

## Files

- Wizard models: `custom_addons/product_margin_report/models/sale_margin_report.py`
- Views / menu: `custom_addons/product_margin_report/views/sale_margin_report_views.xml`
- Security: `custom_addons/product_margin_report/security/`

