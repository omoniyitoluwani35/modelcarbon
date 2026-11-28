import logging

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)
MAX_PER_RUN = 200  # the rest go on the next run


class ResPartner(models.Model):
    _inherit = 'res.partner'

    portal_push_date = fields.Datetime(string='Last Portal Push', readonly=True, copy=False,
                                       help='When this hospital was last sent to the provider portal. '
                                            'Edits made after this date are sent on the next hourly run.')


class ProviderProfile(models.Model):
    _inherit = 'provider.profile'

    def action_upload(self):
        """Stamp the push date of every hospital on a profile that uploaded successfully
        (manual uploads and the hourly run alike)."""
        # transaction time with microseconds (fields.Datetime.now() drops them, which made an edit
        # saved in the same second look newer than the push and re-sent it on the next run)
        started = self.env.cr.now()
        res = super().action_upload()
        partners = self.filtered(lambda d: d.state == 'post').line_ids.partner_id
        if partners:
            # plain SQL so stamping the push date does not change write_date (which would re-queue them)
            self.env.cr.execute("UPDATE res_partner SET portal_push_date = %s WHERE id IN %s",
                                (started, tuple(partners.ids)))
            partners.invalidate_recordset(['portal_push_date'])
        return res

    @api.model
    def cron_push_hospital_edits(self, limit=MAX_PER_RUN):
        """Hourly: re-upload hospitals edited after their last push - update only.

        Only hospitals already on the portal (a posted Provider Profile) are sent, with the login
        they were uploaded with. New hospitals are created by uploading a Provider Profile by hand;
        the portal creates the company, its contact and the user from that.
        """
        cr = self.env.cr
        cr.execute("""
            SELECT p.id FROM res_partner p
             WHERE p.hcp IS TRUE AND p.active IS TRUE AND COALESCE(p.name, '') <> ''
               AND (p.portal_push_date IS NULL OR p.write_date > p.portal_push_date)
               AND EXISTS (SELECT 1 FROM profile_line l JOIN provider_profile pp ON pp.id = l.doc_id
                            WHERE l.partner_id = p.id AND pp.state = 'post')
             ORDER BY p.write_date
             LIMIT %s""", (limit,))
        ids = [row[0] for row in cr.fetchall()]
        if not ids:
            return
        Line = self.env['profile.line'].sudo()
        lines = []
        for hospital in self.env['res.partner'].sudo().browse(ids):
            prev = Line.search([('partner_id', '=', hospital.id), ('parent_state', '=', 'post')],
                               order='id desc', limit=1)
            if prev.name:
                lines.append((0, 0, {'partner_id': hospital.id, 'name': prev.name, 'exist_flag': True}))
        if not lines:
            return
        try:
            with cr.savepoint():
                doc = self.sudo().create({'date': fields.Date.context_today(self), 'line_ids': lines})
                doc.action_upload()
                if doc.state != 'post':
                    raise UserError("upload did not complete")
        except Exception:
            _logger.exception("Provider portal push failed; the same hospitals will be retried next run")
            return
        _logger.info("Provider portal push: %s hospital(s) updated in %s", len(lines), doc.name)
