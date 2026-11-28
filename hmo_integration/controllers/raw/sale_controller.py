from odoo import http 
from odoo.http import request
from datetime import date,datetime
from odoo.exceptions import UserError
from odoo import _, api, fields, models
import json
from json import dumps

#http://localhost:8069/web/session/authenticate 

class SaleOrderController(http.Controller):

    #@http.route('/api/get_order',type='http', auth="user", methods=['GET'], csrf=False)
    def product_details(self, **kwargs):
        response = []
        products = []
        
        if len(kwargs) == 0:
            products = request.env['product.template'].sudo().search([])
            kwargs['slug'] = 'sluggish'
        elif len(kwargs) == 1:
            products = request.env['product.template'].sudo().search([('external_id','=',kwargs['external_id'])])
        for rec in products:
            response.append({
            'id':rec.id,
            'name':rec.name,
            'added':kwargs['slug']
            })
        return json.dumps(response)
    
   
    @http.route('/api/post_order',type='json', auth="user", methods=['POST'], csrf=False)
    def post_order(self, **kwargs):
        merchant = request.env['res.partner'].sudo().search([('ref','=',kwargs['merchant_id'])],limit=1)
        kwargs['merchant_id'] = merchant.id
        partner = request.env['res.partner'].sudo().search([('ref','=',kwargs['partner_id'])],limit=1)
        kwargs['partner_id'] = partner.id
        currency = request.env['res.currency'].sudo().search([('name','=',kwargs['currency_id'])],limit=1)
        kwargs['currency_id'] = currency.id
        str1 = str(kwargs).replace("\'", "\"")
        datadump = json.loads(str1)
        lines = datadump['order_line']
        for line in lines:
            product_tem = request.env['product.template'].sudo().search([('external_id','=',line['product_id'])],limit=1)
            product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
            line['product_id'] = product.id
        #return datadump
        datadump.pop('order_line')
        
        good_request = request.env['sale.order'].sudo().create(datadump)
        for line in lines:
            line['order_id'] = good_request.id
            line_request = request.env['sale.order.line'].sudo().create(line)
        if good_request:
            return "success"
        else:
            return "something happened"
    
   # @http.route('/api/post_products',type='json', auth="user", methods=['POST'], csrf=False)
    def post_products(self, **kwargs):
        cnt = 0
        str1 = str(kwargs).replace("\'", "\"")
        x_import = json.loads(str1)
        partners = x_import['data']
        #return partners
        for partner in partners:
            good_request=request.env['res.partner'].sudo().create(partner)
            cnt += 1
        if cnt > 1:
            return json.dumps("create success")
        else:
            return "something happened"
    
    @http.route('/api/post_cashtoken_order',type='json', auth="user", methods=['POST'], csrf=False)
    def post_cashtoken_order(self, **kwargs):
        invs = request.env['account.move'].sudo().search([('celd_ref','=',kwargs['transaction_ref'])])
        if not invs:
            #partner = request.env['res.partner'].sudo().search([('external_id','=',kwargs['external_id'])],limit=1)
            partner = request.env['res.partner'].sudo().search([('category_id.name','=','online_customers')],limit=1)
            user = request.env['res.users'].sudo().search([('name','ilike','CeLD')],limit=1)
            line_ids = []
            product_tem = request.env['product.template'].sudo().search([('name','ilike','CashToken')],limit=1)
            product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
            company_id = request.env['res.company'].sudo().search([('name','ilike','CeLD')],limit=1)
            currency = request.env['res.currency'].sudo().search([('name','=',kwargs['currency_id'])],limit=1)
            if currency.id != company_id.currency_id.id:
                local_amount = currency._convert(kwargs['amount'], company_id.currency_id,company_id,kwargs['purchase_date'])
            else:
                local_amount = kwargs['amount']
            inv_account = request.env['account.account'].search([('user_type_id.name', '=', 'Receivable')],limit=1)
            income_account = product._get_product_accounts()['income']
            account_id = income_account.id
            #good_request = request.env['product.template'].sudo().create(kwargs)
            
            #create invoice
            line_1= {
                'debit': local_amount,
                'account_id': inv_account.id,
                'partner_id': partner.id,
                'exclude_from_invoice_tab': True,
                'amount_currency': kwargs['amount'],
                'currency_id': currency.id,
                'date': kwargs['purchase_date'],
            }
            line_ids.append((0,0,line_1))
        
            line_2= {
                'name': product.name,
                'credit': local_amount,
                'account_id': income_account.id,
                'quantity': 1,
                'price_unit': product_tem.list_price,
                'product_id':product.id,
                'amount_currency': kwargs['amount'] * -1,
                'currency_id': currency.id,
            }
            line_ids.append((0,0,line_2))
            
            #self.ensure_one()
            journals = request.env['account.move'].with_context(default_move_type='out_invoice')._get_default_journal()
            for j in journals:
                journal = j
            
            
            invoice = {
                    'move_type': 'out_invoice',
                    'invoice_user_id': user.id,
                    'partner_id': partner.id,
                    'line_ids': line_ids,
                    'journal_id': journal.id,
                    'currency_id': currency.id,  
                    'date': kwargs['purchase_date'],
                    'celd_ref': kwargs['transaction_ref']
            }
            moves = request.env['account.move'].with_context(default_type='out_invoice').create(invoice)
            for move in moves:
                move.sudo()._post(False)
            
            #create payment
            pay_method = request.env['account.payment.method'].search([('name','=','Manual')])
            #bank_account = self.env['account.account'].search([('tag_ids.name', '=', 'cashtoken_online'),('user_type_id.name', '=', 'Bank and Cash')],limit=1)
            journal = request.env['account.journal'].search([('journal_group_ids.name', 'ilike', 'cashtoken')],limit=1)
            pay_line_ids =[]
            move_type='inbound' 
            
            line_3= {   
                'debit': local_amount, 
                'account_id': journal.default_account_id.id,
                'currency_id': currency.id,
                'name': "CashToken purchase for " + partner.name,
                'amount_currency': kwargs['amount']  
            }
            pay_line_ids.append((0,0,line_3))
        
            line_4= {
                'name': "CashToken purchase for " + partner.name,
                'credit': local_amount,
                'account_id': inv_account.id,
                'partner_id': partner.id,
                'currency_id': currency.id,
                'amount_currency': kwargs['amount'] * -1
            }
            pay_line_ids.append((0,0,line_4))
                
            payment = {
                'payment_type': move_type,
                'date':kwargs['purchase_date'],
                'ref': "CashToken purchase for " + partner.name,
                #'invoice_user_id': pays.current_user.id,
                'partner_id': partner.id,
                'journal_id': journal.id,
                'currency_id': currency.id,
                'amount': kwargs['amount'],
                'payment_method_id': pay_method[0].id,
                'partner_type': 'customer',
                'line_ids':pay_line_ids,
                'cheque_reference':kwargs['transaction_ref'],
            }
            pay_moves = request.env['account.payment'].with_context(default_type=move_type).create(payment)
            pay_moves.action_post()
            
            invoices = request.env['account.move.line'].search([('move_id','in',(moves.id,pay_moves.id)),('account_id.user_type_id.name', '=', 'Receivable')])
            for invoice in invoices:
                if invoice.move_id.state == 'posted':
                    invoice.reconcile()
        
    @http.route('/api/post_cashtoken_gifting',type='json', auth="user", methods=['POST'], csrf=False)
    def post_cashtoken_gifting_new(self, **kwargs):
        invs = request.env['account.move'].sudo().search([('celd_ref','=',kwargs['transaction_ref'])])
        if not invs:
            user = request.env['res.users'].sudo().search([('name','ilike','CeLD')],limit=1)
            move = request.env['account.move'].search([])
            move.post_gifting_revenue(round(kwargs['amount'],2),kwargs['transaction_ref'])
    
    def post_cashtoken_gifting(self, **kwargs):
        user = request.env['res.users'].sudo().search([('name','ilike','CeLD')],limit=1)
        line_ids = []
        
        partner = request.env['res.partner'].sudo().search([('external_id','=',kwargs['external_id'])],limit=1)
        cashtoken = request.env['cashtoken.split'].sudo().search([('partner_id','=',partner.id),('state','=','confirm')],limit=1)
        product_tem = request.env['product.template'].sudo().search([('name','ilike','CashToken')],limit=1)
        product = request.env['product.product'].sudo().search([('product_tmpl_id','=',product_tem.id)],limit=1)
        debit_account = request.env['account.account'].search([('revenue_suspense', '=',True)],limit=1)
        journal_id = request.env['account.journal'].search([('code', '=','MISC')],limit=1)
        t_date = kwargs['gifting_date']
        #raise UserError(_("lines %s") % cashtoken.name)
        if cashtoken:
            move = {
                'narration': partner.name + " cashtoken revenue cashtoken split",
                'journal_id': journal_id.id,
                'date': t_date,
                'move_type': 'entry'
            }			   
            
            for line in cashtoken.line_ids:	
                if line.basis == 'unearned':
                    credit = round((kwargs['quantity'] * line.amount),2)
                    #credit_tot += credit
                    move_line2 = (0, 0, {
                        #'name': trans.name,
                        'account_id': line.account_id.id,
                        'date': t_date,		
                        'date_maturity':t_date,		
                        'debit': 0.0,
                        'credit': credit,
                        'journal_id': journal_id.id,
                    })
                    line_ids.append(move_line2)
                               
                    move_line = (0, 0, {
                        #'name': trans.name,
                        'account_id': debit_account.id,
                        'date':t_date, 
                        'date_maturity':t_date, 
                        'debit': credit,
                        'credit': 0.0,
                        'journal_id': journal_id.id,
                    })
                    line_ids.append(move_line)
                    
                    #yjj = kwargs['hool']
                    move.update({'line_ids': line_ids})
                    #raise UserError(_("lines %s") % move)
                    moves = request.env['account.move'].create(move)
                    moves.post()