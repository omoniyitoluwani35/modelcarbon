from odoo import http 
from odoo.http import request
import json
from json import dumps

#http://localhost:8069/web/session/authenticate 

class PGSMods(http.Controller):        
    @http.route('/api/pgs_post_order',type='json', auth="user", methods=['POST'], csrf=False)
    def pgs_post_order(self, **kwargs):
        partner = request.env['res.partner'].sudo().search([('ref','=',kwargs['customer_id'])],limit=1)
        user = request.env['res.users'].sudo().search([('name','ilike','PGS')],limit=1)
        line_ids = []
        product_tem = request.env['product.template'].sudo().search([('name','ilike','raffle')],limit=1)
        product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
        company_id = request.env['res.company'].sudo().search([('name','ilike','PGS')],limit=1)
        currency = request.env['res.currency'].sudo().search([('name','=',kwargs['currency'])],limit=1)
        if currency.id != company_id.currency_id.id:
            local_amount = currency._convert(kwargs['amount'], company_id.currency_id,company_id,kwargs['purchase_date'])
        else:
            local_amount = kwargs['amount']
        inv_account = request.env['account.account'].search([('user_type_id.name', '=', 'Receivable')],limit=1)
        income_account = product._get_product_accounts()['income']
        #account_id = income_account.id
        #good_request = request.env['product.template'].sudo().create(kwargs)
        
        #create invoice
        line_1= {
            'debit': local_amount,
            'account_id': inv_account.id,
            'partner_id': partner.id,
            'exclude_from_invoice_tab': True,
            'amount_currency': kwargs['amount'],
            'currency_id': currency.id,
        }
        line_ids.append((0,0,line_1))
    
        line_2= {
            'name': product.name,
            'credit': local_amount,
            'account_id': income_account.id,
            'quantity': 1,
            'price_unit': kwargs['amount'],
            'product_id':product.id,
            'amount_currency': kwargs['amount'] * -1,
            'currency_id': currency.id,
        }
        line_ids.append((0,0,line_2))
        
        #request.ensure_one()
        journal = request.env['account.move'].with_context(default_move_type='out_invoice')._get_default_journal()
        invoice = {
                'move_type': 'out_invoice',
                #'invoice_user_id': user.id,
                'partner_id': partner.id,
                'line_ids': line_ids,
                'journal_id': journal.id,
                'currency_id': currency.id,  
                'invoice_date':kwargs['purchase_date'],
                'ref': kwargs['transaction_ref'],
                'company_id': company_id.id
        }
        #moves = request.env['account.move'].with_context(default_type='out_invoice').create(invoice)
        moves = request.env['account.move'].with_context(default_type='out_invoice',check_move_validity=False).create(invoice)
        for move in moves:
            move.sudo()._post(False)
        
        #create payment
        pay_method = request.env['account.payment.method'].search([('name','=','Manual')])
        #bank_account = self.env['account.account'].search([('tag_ids.name', '=', 'cashtoken_online'),('user_type_id.name', '=', 'Bank and Cash')],limit=1)
        journal = request.env['account.journal'].search([('journal_group_ids.name', 'ilike', 'raffle')],limit=1)
        pay_line_ids =[]
        move_type='inbound' 
        
        line_3= {   
            'debit': local_amount, 
            'account_id': journal.default_account_id.id,
            'currency_id': currency.id,
            #'name': "Raffle purchase for " + kwargs['msisdn'],
            'partner_id': partner.id,
            'amount_currency': kwargs['amount'] 
        }
        pay_line_ids.append((0,0,line_3))
    
        line_4= {
            #'name': "CashToken purchase for " + kwargs['msisdn'],
            'credit': local_amount,
            'account_id': inv_account.id,
            'partner_id': partner.id,
            'currency_id': currency.id,
            'amount_currency':kwargs['amount'] * -1
        }
        pay_line_ids.append((0,0,line_4))
            
        payment = {
            'payment_type': move_type,
            'date':kwargs['purchase_date'],
            #'ref': "Raffle purchase by " + kwargs['msisdn'],
            #'invoice_user_id': pays.current_user.id,
            'partner_id': partner.id,
            'journal_id': journal.id,
            'currency_id': currency.id,
            'amount': kwargs['amount'],
            'payment_method_id': pay_method[0].id,
            'partner_type': 'customer',
            'line_ids':pay_line_ids,
            'cheque_reference':kwargs['transaction_ref'],
            'company_id': company_id.id
        }
        pay_moves = request.env['account.payment'].with_context(default_type=move_type).create(payment)
        pay_moves.action_post()
        
        invoices = request.env['account.move.line'].search([('move_id','in',(moves.id,pay_moves.move_id.id)),('account_id.user_type_id.name', '=', 'Receivable')])
        #for invoice in invoices:
        #   if invoice.move_id.state == 'posted':
        invoices.reconcile()
        
        #create distribution transactions
        if invoices:
            return "success"
        else:
            return "something happened"
 
    @http.route('/api/pgs_post_wins',type='json', auth="user", methods=['POST'], csrf=False)
    def pgs_post_wins(self, **kwargs):
        partner = request.env['res.partner'].sudo().search([('ref','=',kwargs['vendor_id'])],limit=1)
        user = request.env['res.users'].sudo().search([('name','ilike','PGS')],limit=1)
        line_ids = []
        product_tem = request.env['product.template'].sudo().search([('name','ilike','raffle')],limit=1)
        product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
        company_id = request.env['res.company'].sudo().search([('name','ilike','PGS')],limit=1)
        currency = request.env['res.currency'].sudo().search([('name','=',kwargs['currency'])],limit=1)
        if currency.id != company_id.currency_id.id:
            local_amount = currency._convert(kwargs['amount'], company_id.currency_id,company_id,kwargs['date'])
        else:
            local_amount = kwargs['amount'] 
        inv_account = request.env['account.account'].search([('user_type_id.name', '=', 'Payable')],limit=1)
        expense_account = product._get_product_accounts()['expense']
        #account_id = expense_account.id
        #good_request = request.env['product.template'].sudo().create(kwargs)
        
        #create invoice
        line_1= {
            'credit': local_amount,
            'account_id': inv_account.id,
            'partner_id': partner.id,
            'exclude_from_invoice_tab': True,
            'amount_currency': kwargs['amount'] * -1,
            'currency_id': currency.id,
        }
        line_ids.append((0,0,line_1))
    
        line_2= {
            'name': kwargs['description'],
            'debit': local_amount,
            'account_id': expense_account.id,
            'quantity': 1,
            'price_unit': kwargs['amount'],
            'product_id':product.id,
            'amount_currency': kwargs['amount'] ,
            'currency_id': currency.id,
        }
        line_ids.append((0,0,line_2))
        #return local_amount
        #request.ensure_one()
        journal = request.env['account.move'].with_context(default_move_type='in_invoice')._get_default_journal()
        invoice = {
                'move_type': 'in_invoice',
                'invoice_date': kwargs['date'],
                'partner_id': partner.id,
                'line_ids': line_ids,
                'journal_id': journal.id,
                'currency_id': currency.id,  
                'ref': kwargs['description'],
                'company_id': company_id.id
        }
        moves = request.env['account.move'].with_context(default_type='in_invoice').create(invoice)
        for move in moves:
            move.sudo()._post(False)
        
        if moves:
            return "success"
        else:
            return "something happened"
    
    @http.route('/api/pgs_generate_pins',type='json', auth="user", methods=['POST'], csrf=False)
    def pgs_generate_pins(self, **kwargs):
        partner = request.env['res.partner'].sudo().search([('ref','=',kwargs['merchant_id'])],limit=1)
        user = request.env['res.users'].sudo().search([('name','ilike','PGS')],limit=1)
        line_ids = []
        product_tem = request.env['product.template'].sudo().search([('tag_ids','ilike','raffle')],limit=1)
        product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
        company_id = request.env['res.company'].sudo().search([('name','ilike','PGS')],limit=1)
        source = request.env['stock.location'].sudo().search([('tags','=','customer')],limit=1)
        dest = request.env['stock.location'].sudo().search([('tags','=','online')],limit=1)
        picking = request.env['stock.picking.type'].sudo().search([('sequence_code','=','INTRN')],limit=1)
        
        #create stock_move
    
        line_2= {
            'product_uom_qty': kwargs['quantity'],
            'product_id':product.id,
            'name':product.name,
            'product_uom': product.uom_id.id,
            'location_id': source.id,
            'location_dest_id':dest.id,
            'quantity_done':kwargs['quantity'],
            'partner_id': partner.id,
        }
        line_ids.append((0,0,line_2))
        
        #self.ensure_one()
        stock = {
                'picking_type_code': 'internal',
                'picking_type_id':picking.id,
                'scheduled_date': kwargs['date'],
                'partner_id': partner.id,
                'move_ids_without_package': line_ids,
                'location_id': source.id,
                'location_dest_id':dest.id,
                'company_id': company_id.id
               
        }
        moves = request.env['stock.picking'].create(stock)
        moves.button_validate()
        #for move in moves:
        #    move.sudo()._post(False)
        
        if moves:
            return "success"
        else:
            return "something happened"
    
    @http.route('/api/pgs_consume_pins',type='json', auth="user", methods=['POST'], csrf=False)
    def pgs_consume_pins(self, **kwargs):
        partner = request.env['res.partner'].sudo().search([('ref','=',kwargs['merchant_id'])],limit=1)
        user = request.env['res.users'].sudo().search([('name','ilike','PGS')],limit=1)
        line_ids = []
        product_tem = request.env['product.template'].sudo().search([('tag_ids','ilike','raffle')],limit=1)
        product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
        company_id = request.env['res.company'].sudo().search([('name','ilike','PGS')],limit=1)
        source = request.env['stock.location'].sudo().search([('tags','=','online')],limit=1)
        dest = request.env['stock.location'].sudo().search([('tags','=','consumption')],limit=1)
        picking = request.env['stock.picking.type'].sudo().search([('sequence_code','=','INTRN')],limit=1)
        
        #create stock_move
    
        line_2= {
            'product_uom_qty': kwargs['quantity'],
            'product_id':product.id,
            'name':product.name,
            'product_uom': product.uom_id.id,
            'location_id': source.id,
            'location_dest_id':dest.id,
            'quantity_done':kwargs['quantity'],
            'partner_id': partner.id,
        }
        line_ids.append((0,0,line_2))
        
        #self.ensure_one()
        stock = {
                'picking_type_code': 'internal',
                'picking_type_id':picking.id,
                'scheduled_date': kwargs['date'],
                'partner_id': partner.id,
                'move_ids_without_package': line_ids,
                'location_id': source.id,
                'location_dest_id':dest.id,
                'company_id': company_id.id
               
        }
        moves = request.env['stock.picking'].create(stock)
        moves.button_validate()
        #for move in moves:
        #    move.sudo()._post(False)
        
        if moves:
            return "success"
        else:
            return "something happened"