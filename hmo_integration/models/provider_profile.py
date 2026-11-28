from datetime import datetime,date
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps

class providerprofilelines (models.Model):# Name class
    _name = 'profile.line'
    _description = 'Provider Profile Line'
	
    name = fields.Char(string="Login")
    partner_id = fields.Many2one('res.partner', string="HCP", domain="[('hcp','=',True)]")
    #last_updated = fields.Datetime(related='partner_id._last_update', string="Last Updated")
    doc_id = fields.Many2one('provider.profile', string='Profile Document')
    exist_flag = fields.Boolean(string='Already Created')
    parent_state = fields.Selection(related='doc_id.state', string='State')

    @api.onchange('partner_id')
    def _check_exist(self):
        for rec in self:
            op = self.env['profile.line'].search([('parent_state','=','post'),('partner_id','=',rec.partner_id.id)])
            if op:
                rec.exist_flag = True
            else:
                rec.exist_flag = False

class providerprofiles (models.Model):# Name class
    _name = 'provider.profile'
    _description = 'Provider Profile'
    
    name = fields.Char(string = 'Number', default='/', readonly=True)
    line_ids = fields.One2many('profile.line','doc_id', string='Lines')
    date = fields.Date(string="Date", required=True)
    state=fields.Selection([('draft','Draft'),('post','Posted'),('cancel','Cancelled')], string='State', default='draft')

    def action_cancel(self):
        self.write({'state': 'cancel'})
                
    def action_upload(self):
        for rec in self:
            if rec.line_ids:
                line_count = 0
                for ai in rec.line_ids:
                    line_count += 1
                    if line_count == 2:
                        break
                        
                lines=[]
                cnt = total = cumm = 0
                for line in rec.line_ids:
                    line_1= {
                        'name': line.partner_id.name.replace("'","").replace('"',''),
                        'id': line.partner_id.id,
                        'username': line.name,
                        'last_updated': rec.json_serial(line.partner_id.write_date),
                    }
                    lines.append(line_1)
                    total +=1
                    cnt += 1
                    if cnt == 50:
                        url='api/post_companies'
                        response = self.env['api.poster'].post_json(url,lines,cnt)
                        if "success" in str(response):
                            cumm = total
                            cnt = 0
                            lines = []
                        else:
                            raise UserError(_('%s Records were uploaded before an error occurred: %s') % (cumm,response))
                if total > cumm:
                    if line_count == 2:
                        url='api/post_companies'
                    else:
                        url='api/post_company'
                    response = self.env['api.poster'].post_json(url,lines,line_count)
                    if "success" in str(response) or line_count == 1:
                        cumm = total
                        cnt = 0
                        lines = []
                    else:
                        raise UserError(_('%s Records were uploaded before an error occurred: %s') % (cumm,response))
                if cumm == total:
                    rec.state = 'post'
                    
                    
    def json_serial(self,obj):
        """JSON serializer for objects not serializable by default json code"""
        if isinstance(obj, (datetime, date)):
            nuda = datetime.strftime(obj, '%Y-%m-%d')
            return nuda
        raise TypeError ("Type %s not serializable" % type(obj))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('profdoc.seq') or '/'
        return super().create(vals_list)