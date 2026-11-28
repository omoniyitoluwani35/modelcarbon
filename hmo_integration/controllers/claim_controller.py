from odoo import http 
from odoo.http import request
import json
from json import dumps
from datetime import datetime

class ClaimController(http.Controller):
    @http.route('/api/post_request',type='json', auth="user", methods=['POST'], csrf=False)
    def auth_request(self, **kwargs):
        cnt = 0
        str1 = str(kwargs).replace("\'", "\"")
        x_import = json.loads(str1)
        if x_import['data']:
            claims = x_import['data']
        else:
            claims = x_import
        
        for claim in claims:
            exist = request.env['purchase.order'].sudo().search([('api_ref','=',claim['name'])])
            if exist:
                continue
            else:
                #create claim
                hcp = request.env['res.partner'].sudo().search([('ref','=',claim['partner_id'])],limit=1)
                enrollee = request.env['enrollee'].sudo().search([('ref','=',claim['enrollee'])],limit=1)
                diags = []
                for diag in claim['diags']:
                    diags.append((0,0,diag))
                dd = ad = True
                if claim['admission_date'] == '':
                    ad = False
                if claim['discharge_date'] == '':
                    dd = False
                    
                json_data = {
                    'partner_id' : claim['partner_id'],
                    'enrollee_id' : claim['enrollee'],
                    'date_order' : datetime.strftime(datetime.now(), '%Y-%m-%d %H:%M:%S'),
                    'admission_date': ad and datetime.strptime(claim['admission_date'],'%Y-%m-%d %H:%M:%S') ,
                    'discharge_date': dd and datetime.strptime(claim['discharge_date'],'%Y-%m-%d %H:%M:%S'),
                    'currency_id': 120,
                    'claim_type': 'claim',
                    'api_ref': claim['name'],
                    'diagnosis_lines': claim['diags']
                    }
                claim_request=request.env['purchase.order'].sudo().create(json_data)
                enclaim = request.env['purchase.order'].sudo().search([('api_ref','=',claim['name'])])
                enclaim._onchange_enrollee()
                #claim_request.state = 'auth claim'
                cnt += 1
        #return claims
        if cnt > 0:
            return json.dumps("{'message':'create success'}")
        else:
            return json.dumps("{'message':'something happened'}")
            
   
    def auth_one_request_old(self, **kwargs):
        cnt = 0
        str1 = str(kwargs).replace("\'", "\"")
        claim = json.loads(str1)     
        #return claims['name']
        #for claim in claims:
        exist = request.env['purchase.order'].sudo().search([('api_ref','=',claim['name'])])
        #if exist:
        #    flag = True
        if not exist:
            #create claim
            hcp = request.env['res.partner'].sudo().search([('ref','=',claim['partner_id'])],limit=1)
            enrollee = request.env['enrollee'].sudo().search([('ref','=',claim['enrollee'])],limit=1)
            diags = []
            #diag_str = claim['diags']
            #diag_str = diag_str.replace('}]','}').replace('[{','{')
            #invoice_line = inv1.replace('[0, 0,','')
            for diag in claim['diags']:
                diags.append((0,0,diag))
            dd = ad = True
            if claim['admission_date'] == '':
                ad = False
            if claim['discharge_date'] == '':
                dd = False
                
            json_data = {
                'partner_id' : claim['partner_id'],
                'enrollee_id' : claim['enrollee'],
                'date_order' : datetime.strftime(datetime.now(), '%Y-%m-%d %H:%M:%S'),
                'admission_date': ad and datetime.strptime(claim['admission_date'],'%Y-%m-%d %H:%M:%S') ,
                'discharge_date': dd and datetime.strptime(claim['discharge_date'],'%Y-%m-%d %H:%M:%S'),
                'currency_id': 120,
                'claim_type': 'claim',
                'api_ref': claim['name'],
                'diagnosis_lines': diags
                }
            #return claim
            claim_request=request.env['purchase.order'].sudo().create(json_data)
            enclaim = request.env['purchase.order'].sudo().search([('api_ref','=',claim['name'])])
            enclaim._onchange_enrollee()
            #claim_request.state = 'auth claim'
            cnt += 1
        #return claims
        if cnt > 0:
            return json.dumps("{'message':'create success'}")
        else:
            return json.dumps("{'message':'something happened'}")
    

    @http.route('/api/post_one_request',type='json', auth="user", methods=['POST'], csrf=False)
    def auth_one_request(self, **kwargs):
        cnt = 0
        # No need to convert kwargs to a string, directly work with the dictionary
        claim = kwargs

        # Debugging log to check the incoming claim data
        #_logger.info('Received claim data: %s', claim)

        # Proceed with the existing logic
        exist = request.env['purchase.order'].sudo().search([('api_ref','=',claim['name']),('state','not in',('rejected','cancel'))])

        if not exist:
            # Create claim
            hcp = request.env['res.partner'].sudo().search([('ref','=',claim['partner_id'])], limit=1)
            enrollee = request.env['enrollee'].sudo().search([('ref','=',claim['enrollee'])], limit=1)
            diags = [(0, 0, diag) for diag in claim['diags']]
            ad = claim['admission_date'] != ''
            dd = claim['discharge_date'] != ''

            json_data = {
                'partner_id': claim['partner_id'],
                'enrollee_id': claim['enrollee'],
                'date_order': datetime.strftime(datetime.now(), '%Y-%m-%d %H:%M:%S'),
                'admission_date': ad and datetime.strptime(claim['admission_date'], '%Y-%m-%d %H:%M:%S') or False,
                'discharge_date': dd and datetime.strptime(claim['discharge_date'], '%Y-%m-%d %H:%M:%S') or False,
                'currency_id': 120,
                'claim_type': 'claim',
                'api_ref': claim['name'],
                'diagnosis_lines': diags
            }
            
            claim_request = request.env['purchase.order'].sudo().create(json_data)
            enclaim = request.env['purchase.order'].sudo().search([('api_ref', '=', claim['name'])])
            enclaim._onchange_enrollee()
            cnt += 1
        else:
            return json.dumps({"message": "This request has been sent previously and is likely being treated. If this was done over 24 hours ago, you may consider creating and submitting a new request"})
        if cnt > 0:
            return json.dumps({"message": "create success"})
        else:
            return json.dumps({"message": "something happened"})

            
    @http.route('/api/post_claims', type='json', auth="user", methods=['POST'], csrf=False)
    def submit_claims(self, **kwargs):
        try:
            x_import = kwargs.get('params', kwargs)
            
            if isinstance(x_import, dict) and 'data' in x_import:
                claims = x_import['data']
            elif isinstance(x_import, list):
                claims = x_import
            else:
                claims = [x_import]

            cnt = 0
            for claim in claims:
                exist = request.env['purchase.order'].sudo().search([('name', '=', claim['name'])])
                if exist:
                    if exist.state == 'draft claim':
                        ad = claim['admission_date'] and datetime.strptime(claim['admission_date'], '%Y-%m-%d %H:%M:%S') or False
                        dd = claim['discharge_date'] and datetime.strptime(claim['discharge_date'], '%Y-%m-%d %H:%M:%S') or False
                        exist.write({
                            'admission_date': ad,
                            'discharge_date': dd,
                            'order_line': [(0, 0, line) for line in claim['order_line']],
                            'state': 'submitted'
                        })
                        cnt += 1
            
            if cnt > 0:
                return json.dumps({'message': 'create success'})
            else:
                return json.dumps({'message': 'something has happened'})
        except Exception as e:
            return json.dumps({'message': str(e)})


