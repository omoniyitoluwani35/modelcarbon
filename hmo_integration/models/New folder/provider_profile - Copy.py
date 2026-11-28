from datetime import datetime
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps
import requests
import urllib.request
import urllib.parse
import random
import requests
import http.cookiejar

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
    
    def action_upload_request(self):
        for rec in self:
            session_id = rec.auth_login_request()
            if rec.line_ids:
                lines=[]
                for line in rec.line_ids:
                    line_1= {
                        'name': line.partner_id.name,
                        'id': line.partner_id.id,
                        'username': line.name,
                        #'last_updated': line.last_updated,
                    }
                    lines.append(line_1)
                    
                params = {
                    "session_id": session_id,
                    "data": lines,
                    "id": random.randint(0, 1000000000),
                }
                headers = {"Content-Type": "application/json","Cookie":"session_id="+session_id,"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
                url='api/post_companies/'
                resq = requests.post(url, data=json.dumps(params), headers=headers)
                raise UserError(_('%s') % resq.text)
                
    def action_upload(self):
        for rec in self:
            session_id = rec.auth_login()
            if rec.line_ids:
                lines=[]
                for line in rec.line_ids:
                    line_1= {
                        'name': line.partner_id.name,
                        'id': line.partner_id.id,
                        'username': line.name,
                        #'last_updated': line.last_updated,
                    }
                    lines.append(line_1)
                load = json.dumps(lines)
                data = {
                    "params":{"data": eval(load)}               
                }
                headers = {"Content-Type": "application/json","Cookie":"session_id="+session_id,"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
                mydata = json.dumps(data).encode()
                url='api/post_companies'
                req = urllib.request.Request(url=url, data=mydata, headers=headers)
                with urllib.request.urlopen(req) as f:
                    reply=f.read().decode('utf-8')
                           
    
    def auth_login(self):
        headers = {"Content-Type": "application/json","User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
        load = {"db":"ams_p","login":"admin","password":"admin"}
        myurl = 'web/session/authenticate'
       
        data = {
            "jsonrpc": "2.0",
            "params": {"db":"ams_p","login":"admin","password":"admin"},
            "id": random.randint(0, 1000000000),
        }
        mydata = json.dumps(data).encode()
        #raise UserError(_("%s") % mydata)
        res = urllib.request.Request(url=myurl, data=mydata, headers=headers)
                    
        reply = urllib.request.urlopen(res).read().decode('UTF-8')
        response = urllib.request.urlopen(res)
        cookie = response.info().get_all('Set-Cookie')
        sessions = cookie[0].split(';')
        return sessions[0].replace("session_id=","")
            
    def auth_login_json_rpc(self):
        uid = self.env['api.poster'].login()
        return uid
    
    def auth_login_request(self):
        headers = {"Content-Type": "application/json","User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
        myurl = 'web/session/authenticate'
        load_req ={"params": {"db":"ams_p","login":"admin","password":"admin"}}
        resq = requests.post(myurl, data=json.dumps(load_req), headers=headers)
        session_id = resq.cookies.get('session_id', '')
        return session_id
        
    def action_upload_new(self):
        for rec in self:
            #uid = rec.auth_login1()
            if rec.line_ids:
                lines=[]
                for line in rec.line_ids:
                    line_1= {
                        'name': line.partner_id.name,
                        'id': line.partner_id.id,
                        'username': line.name,
                        #'last_updated': line.last_updated,
                    }
                    lines.append(line_1)
                session_id = rec.auth_login()
                load = json.dumps(lines)
                ret = self.env['api.poster'].post_json('res.company','post_coys',load)
                raise UserError(_("Hello %s") % ret)
        
    @api.model
    def create(self, values):
        seq = self.env['ir.sequence'].get('profdoc.seq') or ' '
        values['name'] = str(seq)
        res = super(providerprofiles, self).create(values)
        return res