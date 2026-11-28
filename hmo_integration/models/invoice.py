from datetime import datetime,date
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps


class invoice(models.Model):
    _inherit = 'account.move'
    
    date_updated = fields.Date(string='API Updated On')
   
    def action_upload_invoices(self):
        invoices = self.env['account.move'].search([('move_type','=','in_invoice'),('state','=','posted'),('date_updated','=',None),('payment_state','in',('paid','partial','in_payment')),('partner_id','=',4972)])
        if invoices:
            lines=[]
            cnt = 0
            for invoice in invoices:
                cnt += 1
                invlines = self.env['account.move.line'].search([('move_id','=',invoice.id)])
                inv_lines=[]
                if invlines:
                    for invline in invlines:
                        if not invline.name:
                            continue
                        invline_arg={
                            'product_id':invline.product_id.product_tmpl_id.id,
                            'name': invline.name,
                            'quantity':invline.quantity,
                            'price_unit': invline.price_unit,
                            'enrollee_id': invline.enrollee_id.id,
                            'line_date': invline.line_date and datetime.strftime(invline.line_date,'%Y-%m-%d %H:%M:%S') or ''
                        }
                        inv_lines.append(invline_arg)
                invoice_arg= {
                    'partner_id': invoice.partner_id.id,
                    'name': invoice.name,
                    'invoice_date': datetime.strftime(invoice.invoice_date,'%Y-%m-%d %H:%M:%S'),
                    'move_type': invoice.move_type,
                    'invoice_line_ids': inv_lines,                    
                }
                lines.append(invoice_arg)
            
            if cnt == 1:
                url='api/post_invoice'
                response = self.env['api.poster'].post_json(url,lines,cnt)
            elif cnt > 1:
                url='api/post_invoices'
                response = self.env['api.poster'].post_json(url,lines,cnt)
            if "success" in str(response):
                for invoice in invoices:
                    invoice.date_updated = datetime.now()
                    #continue
            else:
                raise UserError(_('An error occurred: %s') % response)
