from datetime import datetime,date
from odoo import models,fields,api,_
from odoo.exceptions import UserError
import json
from json import dumps
import logging

_logger = logging.getLogger(__name__)

class enrollee(models.Model):
    _inherit = 'enrollee'
    
    api_last_update = fields.Datetime(string='API Last Updated On')

    def action_upload_old(self):
        #for rec in self:
        #enrollees = self.env['enrollee'].search(['|',('active','=',True),('active','!=',True),('api_last_update','!=','write_date')])
        sql = "select code, surname, firstname, othername, hcp,e.id, e.write_date,e.active, t.name plan from enrollee e inner join product_product p on p.id = e.plan inner join product_template t on t.id = p.product_tmpl_id where e.active = 'true' and e.employer <> 7065 and (e.api_last_update is null or DATE(e.api_last_update) <> DATE(e.write_date)) order by e.id"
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
            #test_cnt = 0
            cnt = total = cumm = 0
            url='api/post_enrollees'
            for line in enrollees:
                if line['active'] == True:
                    act = 'true'
                else:
                    act='false'
                enrollee= {
                    'code': self.slasher(line['code']),
                    'surname': self.stroplacer(line['surname']),
                    'othername': line['othername'] and self.stroplacer(line['othername']) or '',
                    'firstname':self.stroplacer(line['firstname']),
                    'hcp':line['hcp'] and line['hcp'] or '',
                    'active': act,
                    'id': line['id'],
                    'last_updated': self.json_serial(line['write_date']),
                    'plan': self.replacer(str(line['plan']))
                }
                lines.append(enrollee)
                #test_cnt += 1
                #if test_cnt == 450:
                #    break
                total +=1
                cnt += 1
                if cnt == 200:
                    response = self.env['api.poster'].post_json(url,lines,cnt)
                    if "success" in str(response):
                        #self.state = 'post'
                        
                        for aline in lines:
                            this = self.env['enrollee'].search([('id','=',int(aline['id']))])
                            #this.api_last_update = this.write_date #aline['last_updated']
                            this.write({'api_last_update':  aline['last_updated']})
                            #raise UserError(_('Test Response: %s') % this.api_last_update)
                        cumm = total
                        cnt = 0
                        lines = []
                    else:
                        raise UserError(_('%s Records were uploaded before an error occurred: %s') % (cumm,response))
                    break
                        
            if total > cumm:
                #if line_count == 2:
                #url2='api/post_enrollees'
                #else:
                #    url='api/post_company'
                response = self.env['api.poster'].post_json(url,lines,line_count)
                if "success" in str(response) or line_count == 1:
                    for aline in lines:
                        this = self.env['enrollee'].search([('id','=',int(aline['id']))])
                        #this.api_last_update = this.write_date #aline['last_updated']
                        this.write({'api_last_update':  aline['last_updated']})
                    cumm = total
                    cnt = 0
                    lines = []
                else:
                    raise UserError(_('%s Records were uploaded before an error occurred: %s') % (cumm,response))
                           
    
    def action_upload(self):
        sql = """
        SELECT code, surname, firstname, othername, hcp, e.id, e.write_date, e.active, t.name plan 
        FROM enrollee e 
        INNER JOIN product_product p ON p.id = e.plan 
        INNER JOIN product_template t ON t.id = p.product_tmpl_id 
        WHERE e.write_date >= '2024-01-01'
        AND e.employer <> 7065 
        AND (e.api_last_update IS NULL OR DATE(e.api_last_update) < DATE(e.write_date)) 
        ORDER BY e.id
        """
        self._cr.execute(sql)
        enrollees = self._cr.dictfetchall()

        if enrollees:
            url = 'api/post_enrollees'
            lines = []
            total = cumm = cnt = 0
            batch_size = 500  # Experiment with this value

            for line in enrollees:
                enrollee = {
                    'code': self.slasher(line['code']),
                    'surname': self.stroplacer(line['surname']),
                    'othername': line['othername'] and self.stroplacer(line['othername']) or '',
                    'firstname': self.stroplacer(line['firstname']),
                    'hcp': line['hcp'] or '',
                    'active': 'true' if line['active'] else 'false',
                    'id': line['id'],
                    'last_updated': self.json_serial(line['write_date']),
                    'plan': self.replacer(str(line['plan']))
                }
                lines.append(enrollee)
                cnt += 1
                total += 1

                # Send data in batches
                if cnt == batch_size:
                    self.send_batch(url, lines)
                    cnt = 0
                    lines = []

            # Send remaining records
            if cnt > 0:
                self.send_batch(url, lines)

    def send_batch(self, url, lines):
        response = self.env['api.poster'].post_json(url, lines, len(lines))
        #_logger.info(response)
        
        if "success" in str(response):
            enrollee_ids = [int(aline['id']) for aline in lines]
            ids_str = ",".join(map(str, enrollee_ids))

            # Execute raw SQL to fetch records from the database
            sql = f"SELECT id FROM enrollee WHERE id IN ({ids_str})"
            self._cr.execute(sql)
            enrollees = self._cr.dictfetchall()
            for enrollee in enrollees:
                updatesql = f"UPDATE enrollee SET api_last_update = '{self.json_serial(fields.Datetime.now())}' WHERE id = {enrollee['id']}"
                self._cr.execute(updatesql)
                #_logger.info(enrollee['id'])
        else:
            raise UserError(_("An error occurred during upload: %s") % response)

    def json_serial(self,obj):
        """JSON serializer for objects not serializable by default json code"""
        if isinstance(obj, (datetime, date)):
            nuda = datetime.strftime(obj, '%Y-%m-%d')
            return nuda
        raise TypeError ("Type %s not serializable" % type(obj))
        
    def stroplacer(self,inputstr):
        s1 = inputstr.replace("'","")
        s5= s1.replace(",","")
        return s5.strip()
        
    def slasher(self,inputstr):
        return inputstr.replace("\\","_")
    
    def replacer(self,inputstr):
        s1 = inputstr.replace('en_US','')
        s2 = s1.replace(':','')
        s3 = s2.replace('}','')
        s4 = s3.replace('{','')
        s5 = s4.replace("'","")
        return s5.strip()