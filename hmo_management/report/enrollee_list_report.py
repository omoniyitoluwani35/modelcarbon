# -*- coding: utf-8 -*-
from datetime import datetime
from odoo import api, fields, models, _

class EnrolleeListReportPrint(models.AbstractModel):
    _name = 'report.hmo_management.enrollee_list_template'
    _description = 'Standard Enrollee List Report Parser'

    @api.model
    def _get_report_values(self, docids, data=None):
        """
        Main entry point for the report values. 
        Using search_read for performance when generating potentially long lists.
        """
        partners = self.env['res.partner'].search_read([('id', 'in', docids)])
        
        return {
            'doc_ids': docids,
            'doc_model': 'res.partner',
            'docs': partners,
            'print_capitation': self._print_list,
            'company': self.env.company,
            'datetime': datetime,
            'context_timestamp': fields.Datetime.context_timestamp,
        }

    def _print_list(self, partner):
        """
        Executes raw SQL to fetch enrollees associated with the HCP.
        Standard list focuses on active enrollees and their assigned plans.
        """
        sql = """
            SELECT e.code, e.surname, e.firstname, e.othername, 
                   COALESCE(t.cap_amount, 0) as cap_amount, t.name 
            FROM enrollee e 
            INNER JOIN product_product p ON p.id = e.plan 
            INNER JOIN product_template t ON p.product_tmpl_id = t.id 
            WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                   OR e.end_date IS NULL) 
              AND e.active = True 
              AND e.hcp = %s 
            ORDER BY e.code
        """
        
        self._cr.execute(sql, (partner['id'],))
        results = self._cr.dictfetchall()
        
        # Modern translation handling for Plan Name
        for row in results:
            row['name'] = self.replacer(row['name'])
            
        return results

    def replacer(self, input_val):
        """
        Safely extracts the string from a translation dict if present.
        In Odoo 19, translated fields in SQL results often return as dicts.
        """
        if isinstance(input_val, dict):
            return input_val.get('en_US') or list(input_val.values())[0]
        return input_val