from datetime import datetime
from odoo import models,fields,api,_
import json
from json import dumps
import urllib.request
import random
from odoo.exceptions import UserError

HOST = 'localhost'
PORT = 8016
DB = 'ams_p'
USER = 'admin'
PASS = 'admin'
    
class poster (models.Model):# Name class
    _name = 'api.poster'
    _description = 'API Poster'
    
    name = fields.Char(string = 'Number', default='/', readonly=True)
    line_ids = fields.One2many('profile.line','doc_id', string='Lines')
    date = fields.Date(string="Date", required=True)
    state=fields.Selection([('draft','Draft'),('post','Posted'),('cancel','Cancelled')], string='State', default='draft')
    
    def json_rpc(self,url, method, params):
        data = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": random.randint(0, 1000000000),
        }
        req = urllib.request.Request(url=url, data=json.dumps(data).encode(), headers={
            "Content-Type":"application/json",
        })
        reply = json.loads(urllib.request.urlopen(req).read().decode('UTF-8'))
        if reply.get("error"):
            raise Exception(reply["error"])
        return reply ["result"]
        
    def call(self,url, service, method, *args):
        return self.json_rpc(url, "call", {"service": service, "method": method, "args": args})
        
    def login(self):
        url = "http://%s:%s/jsonrpc" % (HOST, PORT)
        uid = self.call(url, "common", "login", DB, USER, PASS)
        return uid
    
    def post_json(self, model, action, arg):
        uid = self.login()
        url = "http://%s:%s/jsonrpc" % (HOST, PORT)
        return self.call(url,"object","execute",DB,uid,PASS, model,action, arg)