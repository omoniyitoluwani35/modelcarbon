from datetime import datetime
from odoo import models,fields,api,_
import json
from json import dumps
import urllib.request
import random
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)

HOST = 'localhost'
PORT = 8069
DB = 'AIICODB'
USER = 'info@modelcarbon.com'
PASS = 'polaRITY123#'

    
class poster (models.Model):# Name class
    _name = 'api.poster'
    _description = 'API Poster'
    
        
    def auth_login_main(self,url):
        headers = {"Content-Type": "application/json","User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
        load = {"db":"ams_provider_2","login":"admin","password":"admin"}
        myurl = url + 'web/session/authenticate'
       
        data = {
            "jsonrpc": "2.0",
            "params": {"db":"ams_production","login":"info@isync-consulting.com","password":"polaRITY123#"},
            "id": random.randint(0, 1000000000),
        }
        mydata = json.dumps(data).encode()
        res = urllib.request.Request(url=myurl, data=mydata, headers=headers)
                    
        reply = urllib.request.urlopen(res).read().decode('UTF-8')
        response = urllib.request.urlopen(res)
        cookie = response.info().get_all('Set-Cookie')
        sessions = cookie[0].split(';')
        return sessions[0].replace("session_id=","")
        
    def auth_login(self, url):
        myurl = url + 'web/session/authenticate'
        data = {"jsonrpc": "2.0", "method": "call",
                "params": {"db": DB, "login": USER, "password": PASS}}
        req = urllib.request.Request(url=myurl, data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as response:
            reply = json.loads(response.read().decode('utf-8'))
            cookies = response.info().get_all('Set-Cookie') or []
        if reply.get('error') or not (reply.get('result') or {}).get('uid'):
            err = reply.get('error') or {}
            msg = (err.get('data') or {}).get('message') or err.get('message') or str(reply)
            raise UserError(_("Portal login failed (db=%s, user=%s): %s") % (DB, USER, msg))
        for c in cookies:
            if c.startswith('session_id='):
                return c.split(';')[0].replace('session_id=', '')
        raise UserError(_("Portal login succeeded but no session cookie was returned."))
    
    def post_json(self, url, datas, count):
        server = 'http://%s:%s/' % (HOST, PORT)
        #server = 'https://erp.aiicomultishield.com/'
        session_id = self.auth_login(server)
        load = json.dumps(datas)
        reply=None
        full_url= server + url
        #raise UserError(_('Claims : %s') % load)
        if count > 1:
            data = {
                "params":{"data": eval(load)}               
            }
        else:
            data = {
                "params": eval(load.replace(']','').replace('[',''))  
            }
        headers = {"Content-Type": "application/json","Cookie":"session_id="+session_id,"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
        if isinstance(data, str):
            mydata = data
        else:
            # If it's a dict or list, encode it explicitly
            #data = json.dumps(payload)
            mydata = json.dumps(data).encode()
        #raise UserError(_('Claims : %s') % mydata)
        req = urllib.request.Request(url=full_url, data=mydata, headers=headers)
        with urllib.request.urlopen(req) as f:
            reply=f.read().decode('utf-8')
        _logger.info("Portal push to %s replied: %s", full_url, reply)
        return reply
        
    def post_json2(self, url, datas,count):
        server = 'http://%s:%s/' % (HOST, PORT)
        session_id = self.auth_login(server)
        load = json.dumps(datas)
        #raise UserError(_('Claims : %s') % load)
        reply=None
        full_url=server + url
        if count > 1:
            data = {
                "params":{"data": eval(load)}    
            }
        else:
            load = load.replace(load[0], "", 1)
            load = load.replace('}]}]', '}]}')
            params = eval(load)   
            data = {
                    "params": params  
            }
        headers = {"Content-Type": "application/json","Cookie":"session_id="+session_id,"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36"}
        mydata = json.dumps(data).encode()
        #raise UserError(_('Claims : %s') % mydata)
        req = urllib.request.Request(url=full_url, data=mydata, headers=headers)
        with urllib.request.urlopen(req) as f:
            reply=f.read().decode('utf-8')
        return reply
        
class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _auth_method_my_api_key(cls):
        api_key = request.httprequest.headers.get("Authorization")
        if not api_key:
            raise BadRequest("Authorization header with API key missing")

        user_id = request.env["res.users.apikeys"]._check_credentials(
            scope="rpc", key=api_key
        )
        if not user_id:
            raise BadRequest("API key invalid")
        raise UserError("API key invalidated")
        request.update.env(user=user_id.id)