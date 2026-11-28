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
            
    @http.route('/api/post_one_request',type='json', auth="user", methods=['POST'], csrf=False)
    def auth_one_request(self, **kwargs):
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
            #return json_data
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
            
    @http.route('/api/post_claims',type='json', auth="user", methods=['POST'], csrf=False)
    def submit_claims(self, **kwargs):
        cnt = 0
        str1 = str(kwargs).replace("\'", "\"")
        x_import = json.loads(str1)
        if x_import['data']:
            claims = x_import['data']
        else:
            claims = x_import
        lines = []
        for claim in claims:
            exist = request.env['purchase.order'].sudo().search([('name','=',claim['name'])])
            if exist:
                if exist.state == 'draft claim':
                    if claim['admission_date'] == '':
                        ad = False
                    else:
                        ad = datetime.strptime(claim['admission_date'],'%Y-%m-%d %H:%M:%S')
                    if claim['discharge_date'] == '':
                        dd = False
                    else:
                        dd = datetime.strptime(claim['discharge_date'],'%Y-%m-%d %H:%M:%S')
                    exist.admission_date: ad
                    exist.discharge_date: dd
                    for line in claim['order_line']:
                        lines.append((0,0,line))
                    exist.order_line = lines
                    exist.state = 'submitted'
                cnt += 1
        if cnt > 0:
            return json.dumps("{'message':'create success'}")
        else:
            return json.dumps("{'message':'something happened'}")
    
    
    @http.route('/api/post_claim',type='json', auth="user", methods=['POST'], csrf=False)
    def submit_claim(self, **kwargs):
        cnt = 0
        str1 = str(kwargs).replace("\'", "\"")
        x_import = json.loads(str1)
        claim = x_import
        #for claim in claims:
        exist = request.env['purchase.order'].sudo().search([('name','=',claim['name'])])
        lines =[]
        if exist:
            if exist.state == 'draft claim':
                if claim['admission_date'] == '':
                    ad = False
                else:
                    ad = datetime.strptime(claim['admission_date'],'%Y-%m-%d %H:%M:%S')
                if claim['discharge_date'] == '':
                    dd = False
                else:
                    dd = datetime.strptime(claim['discharge_date'],'%Y-%m-%d %H:%M:%S')
                exist.admission_date: ad
                exist.discharge_date: dd
                for line in claim['order_line']:
                    lines.append((0,0,line))
                exist.order_line = lines
                exist.state = 'submitted'
                cnt += 1
        if cnt > 0:
            return json.dumps("{'message':'create success'}")
        else:
            return json.dumps("{'message':'something happened'}")