from datetime import datetime,date
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps


class claim(models.Model):
    _inherit = 'purchase.order'
    
    api_last_update = fields.Datetime(string='API Last Updated On')
    api_ref = fields.Char(string='API Ref', readonly=True)
    #state = fields.Selection(selection_add=[('submitted','Submitted')])

    def action_upload_auth(self,cnt=2):
        #for rec in self:
        #claims = self.env['purchase.order'].search([('claim_type','=','claim'),('state','in',('draft claim','auth reject')),('api_ref','!=',False),('api_last_update','=',False)])
        #if claims:
        lines=[]
        for claim in self:
            a_claim= {
                'request_name': claim.api_ref,
                'partner_id': claim.partner_id.id,
                'name': claim.name,
                'state':claim.state,
                'notes': str(claim.note or '')
            }
            lines.append(a_claim)
            #raise UserError(_('%s')% a_claim)
        if cnt >= 2:    
            url='api/post_claims'
        else:
            url='api/post_one_claim'
        response = self.env['api.poster'].post_json(url,lines,cnt)
        #raise UserError(_('%s')% str(response))
        if "success" in str(response):
            #for line in claim:
            claim.api_last_update = claim.write_date
        else:
            raise UserError(_('An error occurred: %s') % response)
    

    def action_upload_auth_requests(self):
        #for rec in self:
        claims = self.env['purchase.order'].search([('analytic_id','not in',(3058,3059)),('claim_type','=','claim'),('state','=','draft claim'),('api_ref','=',False),('api_last_update','=',False)])
        if claims:
            lines=[]
            cnt = 0
            for claim in claims:
                #diags = self.env['diagnosis'].search([('claim_id','=',claim.id)])
                diag_lines=[]
                if claim.diagnosis_lines:
                    for diag in claim.diagnosis_lines:
                        diag_arg={
                            'details':diag.details,
                            'diagnosis': diag.details,
                            'name': diag.name
                        }
                        diag_lines.append((0,0,diag_arg))
                claim_arg= {
                    'partner_id': claim.partner_id.id,
                    'enrollee': claim.enrollee_id.id,
                    'admission_date': claim.admission_date and datetime.strftime(claim.admission_date,'%Y-%m-%d %H:%M:%S') or '',
                    'discharge_date':claim.discharge_date and datetime.strftime(claim.discharge_date,'%Y-%m-%d %H:%M:%S') or '',
                    'date_order': datetime.strftime(claim.date_order,'%Y-%m-%d %H:%M:%S'),
                    'name': claim.name,
                    'request_name': 'NOTHINGHERE',
                    'diags': diag_lines,
                }
                lines.append(claim_arg)
                cnt +=1
            
                if cnt == 100:
                    url='api/post_claims'
                    response = self.env['api.poster'].post_json(url,lines,cnt)
                    if "success" in str(response):
                        for claim in lines:
                            claim.api_last_update = claim['write_date']
                        cnt = 0
                        lines = []
                    else:
                        raise UserError(_('An error occurred: %s') % response)
            
                    
                    
    def json_serial(self,obj):
        """JSON serializer for objects not serializable by default json code"""
        if isinstance(obj, (datetime, date)):
            nuda = datetime.strftime(obj, '%Y-%m-%d')
            return nuda
        raise TypeError ("Type %s not serializable" % type(obj))
        

