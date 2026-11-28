# -*- coding: utf-8 -*-
from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class EnrolleeListCoverageReportPrint(models.AbstractModel):
    _name = 'report.hmo_management.enrollee_list_coverage_template'
    _description = 'Enrollee Coverage Report Parser'

    @api.model
    def _get_report_values(self, docids, data=None):
        # search_read provides a list of dictionaries for performance in large reports
        partners = self.env['res.partner'].search_read([('id', 'in', docids)])
        
        if not partners:
            raise UserError(_("No provider found for the selected records."))

        return {
            'doc_ids': docids,
            'doc_model': 'res.partner',
            'docs': partners,
            'print_capitation': self._print_capitation,
            'sum_capitation': self._sum_capitation,
            # res_company is globally available in modern reports, but we can pass it explicitly
            'company': self.env.company, 
            'datetime': datetime,
            'context_timestamp': fields.Datetime.context_timestamp,
        }

    def _print_capitation(self, partner):
        """Fetches the list of enrollees for a specific HCP."""
        # Base query for private/non-NHIS providers
        sql = """
            SELECT e.code, e.surname, e.firstname, e.othername, 
                   COALESCE(t.cap_amount, 0) as cap_amount, t.name, e.uncapitated 
            FROM enrollee e 
            INNER JOIN product_product p ON p.id = e.plan 
            INNER JOIN product_template t ON p.product_tmpl_id = t.id 
            WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                   OR e.end_date IS NULL) 
              AND e.active = True 
              AND e.hcp = %s 
            ORDER BY e.code
        """

        # Logic for NHIS Providers
        if partner.get('nhis'):
            if partner.get('nhis_capitation_amount', 0) > 0:
                sql = """
                    SELECT e.code, e.surname, e.firstname, e.othername, 
                           COALESCE(h.nhis_capitation_amount, 0) as cap_amount, t.name, e.uncapitated 
                    FROM enrollee e 
                    INNER JOIN product_product p ON p.id = e.plan 
                    INNER JOIN product_template t ON p.product_tmpl_id = t.id 
                    INNER JOIN res_partner h ON h.id = e.hcp 
                    WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                           OR e.end_date IS NULL) 
                      AND e.active = True 
                      AND e.hcp = %s 
                    ORDER BY e.code
                """
        
        # Logic for specialized private capitation rates
        elif partner.get('cap_amount', 0) > 0:
            sql = sql.replace('t.cap_amount', 'h.cap_amount').replace('FROM enrollee e', 'FROM enrollee e INNER JOIN res_partner h ON h.id = e.hcp')

        self._cr.execute(sql, (partner['id'],))
        _res = self._cr.dictfetchall()

        # Modern translation handling for the Plan name
        for row in _res:
            row['name'] = self.replacer(row['name'])
            
        return _res

    def _sum_capitation(self, partner_id):
        """Calculates the total capitation payable."""
        # Default SQL for standard plan-based capitation
        sql = """
            SELECT COALESCE(SUM(t.cap_amount), 0) as caps 
            FROM enrollee e 
            INNER JOIN product_product p ON p.id = e.plan 
            INNER JOIN product_template t ON t.id = p.product_tmpl_id 
            INNER JOIN res_partner r ON r.id = e.hcp 
            WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                   OR e.end_date IS NULL) 
              AND e.active = True 
              AND e.uncapitated = False 
              AND r.capitated = True 
              AND e.hcp = %s
        """

        if partner_id.get('nhis'):
            if partner_id.get('nhis_capitation_amount', 0) > 0:
                sql = """
                    SELECT COALESCE(SUM(h.nhis_capitation_amount), 0) as caps 
                    FROM enrollee e 
                    INNER JOIN res_partner h ON h.id = e.hcp 
                    WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                           OR e.end_date IS NULL) 
                      AND e.active = True 
                      AND e.hcp = %s
                """
        elif partner_id.get('cap_amount', 0) > 0:
            sql = """
                SELECT COALESCE(SUM(h.cap_amount), 0) as caps 
                FROM enrollee e 
                INNER JOIN res_partner h ON h.id = e.hcp 
                WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                       OR e.end_date IS NULL) 
                  AND e.active = True 
                  AND e.hcp = %s 
                  AND e.uncapitated = False 
                  AND h.capitated = True
            """

        self._cr.execute(sql, (partner_id['id'],))
        return self._cr.dictfetchall()

    def replacer(self, input_val):
        """Safely extract string from translation dictionary or return string."""
        if isinstance(input_val, dict):
            return input_val.get('en_US') or list(input_val.values())[0]
        return input_val