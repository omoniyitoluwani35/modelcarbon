from datetime import datetime,date
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps


class product(models.Model):
    _inherit = 'product.template'
    
    api_last_update = fields.Datetime(string='API Last Updated On')

    def action_upload(self):
        
        #products = self.env['product.template'].search(['|',('active','=',True),('active','!=',True),('api_last_update','!=','write_date')])
        sql = "select p.name, p.id, c.name categ, p.write_date from product_template p inner join product_category c on c.id = p.categ_id where api_last_update is null or api_last_update <> p.write_date"
        self._cr.execute(sql)
        products = self._cr.dictfetchall()
        if products:
            line_count = 0
            for ai in products:
                line_count += 1
                if line_count == 2:
                    break
                
            lines=[]
            for line in products:
                product= {
                    'name': self.replacer(str(line['name'])),
                    'default_code': line['id'],
                    'detailed_type': line['categ'],
                }
                lines.append(product)
                
            url='api/post_products'
            response = self.env['api.poster'].post_json(url,lines,line_count)
            if "success" in str(response):
                for line in products:
                    this = self.env['product.template'].search([('id','=',line['id'])])
                    this.api_last_update = line['write_date']
            else:
                raise UserError(_('An error occurred: %s') % response)
                           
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
        s6 = s5.replace('"','')
        return s6.strip()