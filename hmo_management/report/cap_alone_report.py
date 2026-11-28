# -*- coding: utf-8 -*-
from datetime import datetime
from odoo import api, fields, models, _

class CapAloneReportPrint(models.AbstractModel):
    _name = 'report.hmo_management.cap_alone_report_template'
    _description = 'Capitation List Report Parser'

    @api.model
    def _get_report_values(self, docids, data=None):
        # search_read returns a list of dicts. 
        # Using browse is more "Odoo-way" for modern reports, but search_read works for raw SQL
        partners = self.env['res.partner'].search_read([('id', 'in', docids)])
        
        return {
            'doc_ids': docids,
            'doc_model': 'res.partner',
            'docs': partners,
            'print_capitation': self._print_capitation,
            'sum_capitation': self._sum_capitation,
            'context_timestamp': fields.Datetime.context_timestamp,
            'datetime': datetime,
        }

    def _print_capitation(self, partner):
        # Base SQL setup
        # Note: Fixed the 'e' alias issue in the NHIS join
       
        cap_field = "t.cap_amount"
        join_hcp = ""

        if partner.get('nhis') and partner.get('nhis_capitation_amount', 0) > 0:
            cap_field = "h.nhis_capitation_amount"
            join_hcp = "INNER JOIN res_partner h ON h.id = e.hcp"

        elif partner.get('cap_amount', 0) > 0:
            cap_field = "h.cap_amount"
            join_hcp = "INNER JOIN res_partner h ON h.id = e.hcp"

        sql = f"""
            SELECT e.code, e.surname, e.firstname, e.othername, {cap_field}, 
                   t.name, e.uncapitated, o.name as employer 
            FROM enrollee e 
            INNER JOIN res_partner o ON e.employer = o.id 
            INNER JOIN product_product p ON p.id = e.plan 
            INNER JOIN product_template t ON p.product_tmpl_id = t.id 
            {join_hcp}
            WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                   OR e.end_date IS NULL) 
              AND e.active = True 
              AND (e.uncapitated = False OR e.uncapitated IS NULL) 
              AND e.hcp = %s 
            ORDER BY e.code
        """
        self._cr.execute(sql, (partner['id'],))
        return self._cr.dictfetchall()

    def _sum_capitation(self, partner_id):
        cap_field = "t.cap_amount"
        join_hcp = ""
        extra_join = """
            INNER JOIN product_product p ON p.id = e.plan 
            INNER JOIN product_template t ON t.id = p.product_tmpl_id 
            INNER JOIN res_partner r ON r.id = e.hcp
        """
        extra_where = "AND r.capitated = True"

        # NHIS takes full priority (same as your original logic)
        if partner_id.get('nhis'):
            if partner_id.get('nhis_capitation_amount', 0) > 0:
                cap_field = "h.nhis_capitation_amount"
                join_hcp = "INNER JOIN res_partner h ON h.id = e.hcp"
                extra_join = ""  # not needed in this branch
                extra_where = "AND h.capitated = True"

        elif partner_id.get('cap_amount', 0) > 0:
            cap_field = "h.cap_amount"
            join_hcp = "INNER JOIN res_partner h ON h.id = e.hcp"

        sql = f"""
            SELECT COALESCE(SUM({cap_field}), 0) as caps 
            FROM enrollee e 
            {extra_join}
            {join_hcp}
            WHERE (e.end_date >= (SELECT DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '2 month' - INTERVAL '1 day') 
                   OR e.end_date IS NULL) 
              AND e.active = True 
              AND e.hcp = %s 
              AND (e.uncapitated = False OR e.uncapitated IS NULL) 
              {extra_where}
        """

        self._cr.execute(sql, (partner_id['id'],))
        return self._cr.dictfetchall()