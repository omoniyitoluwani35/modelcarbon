from datetime import datetime,date
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps


class enrollee(models.Model):
    _inherit = 'enrollee'
    
    api_last_update = fields.Datetime(string='API Last Updated On')

    def action_upload(self):
        #for rec in self:
        #enrollees = self.env['enrollee'].search(['|',('active','=',True),('active','!=',True),('api_last_update','!=','write_date')])
        sql = "select code, surname, firstname, othername, hcp,e.id, e.write_date,e.active, t.name plan from enrollee e inner join product_product p on p.id = e.plan inner join product_template t on t.id = p.product_tmpl_id where e.active = 'true' and employer <> 7065 and (e.api_last_update is null or DATE(e.api_last_update) <> DATE(e.write_date))"
        #enrollees = self.env['enrollee'].search([('active','=',True),('api_last_update','!=',self.write_date')])
        self._cr.execute(sql)
        enrollees = self._cr.dictfetchall()
        #raise UserError(_('Enrollees: %s') % enrollees)
        if enrollees:
            line_count = 0
            for ai in enrollees:
                line_count += 1
                if line_count == 2:
                    break
                    
            lines=[]
            test_cnt = 0
            for line in enrollees:
                if line['active'] == True:
                    act = 'true'
                else:
                    act='false'
                sn = fn = on = ""
                #if line['othername']:
                #    on = str1.replace("\\","") 
                enrollee= {
                    'code': line['code'],
                    'surname': line['surname'].replace(",","").replace("'",""),
                    'othername': line['othername'] and line['othername'].replace(",","").replace("'","")  or '',
                    'firstname':line['firstname'].replace(",","").replace("'",""),
                    'hcp':line['hcp'],
                    'active': act,
                    'id': line['id'],
                    'last_updated': self.json_serial(line['write_date']),
                    'plan': self.replacer(str(line['plan']))
                }
                lines.append(enrollee)
                test_cnt += 1
                if test_cnt == 100:
                #    break
                    url='api/post_enrollees'
                    response = self.env['api.poster'].post_json(url,lines,line_count)
                    if "success" in str(response):
                        #self.state = 'post'
                        for line in lines:
                            this = self.env['enrollee'].search([('id','=',line['id'])])
                            #this.api_last_update = line['last_updated']
                            this.write({'api_last_update':  line['last_updated']})
                            ##raise UserError(_('Enrollee: %s-%s--%s') % (this.surname,this.write_date,this.api_last_update))
                        test_cnt = 0
                        lines = []
                    else:
                        raise UserError(_('An error occurred: %s') % response)
                    break
                           
    def json_serial(self,obj):
        """JSON serializer for objects not serializable by default json code"""
        if isinstance(obj, (datetime, date)):
            nuda = datetime.strftime(obj, '%Y-%m-%d')
            return nuda
        raise TypeError ("Type %s not serializable" % type(obj))
    
    def replacer(self,inputstr):
        s1 = inputstr.replace('en_US','')
        s2 = s1.replace(':','')
        s3 = s2.replace('}','')
        s4 = s3.replace('{','')
        s5 = s4.replace("'","")
        return s5.strip()